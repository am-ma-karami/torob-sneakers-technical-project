"""Bounded periodic retention and observed photo-byte versions, outside HTTP work."""
import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert

from app.core.config import ROOT, get_settings
from app.db.session import SessionLocal
from app.embeddings.images import primary_photo
from app.models.admin import AdminSession, LoginThrottle, ProductFeedback, ProductOutcome
from app.models.advisor import AdvisorSession
from app.models.ai import AIBudget, AIJob, AIMetric, ProductImageVersion
from app.models.catalog import Shoe
from app.models.observability import AITrace
from app.repositories.embeddings import documents
from app.services.ai_runtime import logger


def cleanup(factory=SessionLocal, now=None, batch=100):
    now = now or datetime.now(timezone.utc)
    deleted: dict[str, int] = {}
    with factory.begin() as session:
        if not session.scalar(text("SELECT pg_try_advisory_xact_lock(73921841)")):
            return deleted
        for model, key, condition in [
            (ProductFeedback, ProductFeedback.id, ProductFeedback.created_at < now - timedelta(days=30)),
            (ProductOutcome, ProductOutcome.id, ProductOutcome.created_at < now - timedelta(days=30)),
            (AdminSession, AdminSession.token_hash, AdminSession.expires_at <= now),
            (LoginThrottle, LoginThrottle.key, LoginThrottle.window_start <= now - timedelta(minutes=15)),
            (AdvisorSession, AdvisorSession.token_hash, AdvisorSession.expires_at <= now),
            (AIJob, AIJob.id, AIJob.expires_at <= now),
            (AITrace, AITrace.id, AITrace.expires_at <= now),
            (AIBudget, AIBudget.key, AIBudget.expires_at <= now),
            (AIMetric, AIMetric.id, AIMetric.created_at < now - timedelta(days=30)),
        ]:
            ids = select(key).where(condition).order_by(key).limit(batch).with_for_update(skip_locked=True)
            result = session.execute(delete(model).where(key.in_(ids)))
            deleted[model.__tablename__] = result.rowcount
    return deleted


def refresh_images(factory=SessionLocal, batch=1):
    if not 1 <= batch <= 50:
        raise ValueError('image_refresh_batch_out_of_range')
    with factory() as session:
        backoff = select(AIJob.payload['shoe_id'].as_integer()).where(
            AIJob.kind == 'image_refresh_failure', AIJob.expires_at > datetime.now(timezone.utc))
        ids = list(session.scalars(select(Shoe.id).outerjoin(ProductImageVersion, Shoe.id == ProductImageVersion.shoe_id)
            .where(Shoe.id.not_in(backoff))
            .order_by(ProductImageVersion.checked_at.asc().nullsfirst(), Shoe.id).limit(batch)))
        docs = documents(session, ids) if ids else []
    refreshed = changed = 0
    for doc in docs:
        try:
            _, metadata = primary_photo(doc, ROOT / '.local/embeddings/images', refresh=True)
            now = datetime.now(timezone.utc)
            with factory.begin() as session:
                version = session.get(ProductImageVersion, doc.shoe_id)
                if version is None:
                    session.add(ProductImageVersion(shoe_id=doc.shoe_id, url=doc.image_url,
                                sha256=metadata['sha256'], checked_at=now))
                else:
                    changed += int(version.sha256 != metadata['sha256'] or version.url != doc.image_url)
                    version.url, version.sha256, version.checked_at = doc.image_url, metadata['sha256'], now
            refreshed += 1
        except Exception as error:
            logger.warning('photo refresh failed product_id=%d type=%s', doc.shoe_id, type(error).__name__)
            # A broken first photo must not starve every other unobserved product.
            # This records retry backoff only; it never invents an observed hash.
            with factory.begin() as session:
                session.execute(insert(AIJob).values(id=str(uuid4()), owner='image-maintenance',
                    kind='image_refresh_failure', status='failed', payload={'shoe_id':doc.shoe_id},
                    expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
    return dict(refreshed=refreshed, changed=changed)


async def maintenance_loop():
    # Delay the first run: startup and TestClient must never download images.
    while True:
        await asyncio.sleep(get_settings().ai_maintenance_seconds)
        try:
            counts = await asyncio.to_thread(cleanup)
            logger.info('AI retention deleted=%s', counts)
            batch = get_settings().ai_image_refresh_batch
            if batch:
                await asyncio.to_thread(refresh_images, batch=batch)
        except Exception as error:
            logger.warning('AI maintenance failed type=%s', type(error).__name__)
