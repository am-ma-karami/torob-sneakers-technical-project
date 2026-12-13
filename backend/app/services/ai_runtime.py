"""Shared admission, accounting and short read transactions around paid calls."""
import asyncio
import hashlib
import hmac
import json
import logging
import secrets
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from threading import BoundedSemaphore
from time import monotonic
from uuid import uuid4

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.observability import event
from app.core.security import client_address
from app.models.ai import AIBudget, AIMetric

_request: ContextVar[dict | None] = ContextVar("ai_request", default=None)
_observations: ContextVar[list | None] = ContextVar("ai_observations", default=None)
_observation_limit = ContextVar('ai_observation_limit', default=32)
_provider_details: ContextVar[dict | None] = ContextVar("ai_provider_details", default=None)
_call_guard: ContextVar[object] = ContextVar('ai_call_guard', default=None)
_admissions: ContextVar[list | None] = ContextVar("ai_admissions", default=None)


@contextmanager
def track_admissions():
    calls: list[bool] = []
    token = _admissions.set(calls)
    try:
        yield calls
    finally:
        _admissions.reset(token)


_slots = BoundedSemaphore(get_settings().ai_max_concurrency)
_development_secret = secrets.token_bytes(32)
logger = logging.getLogger('rad.ai')
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


class AIQuotaExceeded(ValueError):
    pass


@contextmanager
def observe_calls(limit=32):
    """Explicit bounded offline evaluation; contains timing/usage, never prompts."""
    observations: list[dict] = []
    if not 1 <= limit <= 256:
        raise ValueError('invalid_observation_limit')
    token = _observations.set(observations)
    bound = _observation_limit.set(limit)
    try:
        yield observations
    finally:
        _observations.reset(token)
        _observation_limit.reset(bound)


@contextmanager
def guard_calls(guard):
    """Evaluation-local admission; never monkeypatch another request's provider."""
    token = _call_guard.set(guard)
    try:
        yield
    finally:
        _call_guard.reset(token)


@contextmanager
def request_scope(session, request, *, quota_class="public"):
    settings = get_settings()
    secret = settings.ai_hash_secret.get_secret_value().encode()
    if settings.environment == "production" and len(secret) < 32:
        raise RuntimeError("production_ai_hash_secret_required")
    secret = secret or _development_secret
    peer = client_address(request)
    subject = hmac.new(secret, peer.encode(), hashlib.sha256).hexdigest()
    context = dict(session=session, subject=subject, calls=0,
        factory=sessionmaker(session.get_bind(), expire_on_commit=False))
    if quota_class == 'evaluation':
        context.update(minute_limit=settings.evaluation_calls_per_minute,
                       day_limit=settings.evaluation_calls_per_day)
    identity = _request.set(context)
    try:
        yield context
    finally:
        _request.reset(identity)


def in_request(session):
    context = _request.get()
    return bool(context and context['session'] is session)


def end_read_transaction():
    context = _request.get()
    if context:
        session = context['session']
        if session.new or session.dirty or session.deleted or session.in_nested_transaction():
            raise RuntimeError("ai_call_with_pending_database_writes")
        session.rollback()


def reserve(context, now=None):
    now = now or datetime.now(timezone.utc)
    settings = get_settings()
    minute = int(now.timestamp()) // 60
    day = now.strftime('%Y-%m-%d')
    quotas = [(f"peer-minute:{context['subject']}:{minute}", context.get('minute_limit', settings.ai_calls_per_minute), now + timedelta(minutes=2)),
              (f"peer-day:{context['subject']}:{day}", context.get('day_limit', settings.ai_calls_per_day), now + timedelta(days=2)),
              (f"global:{day}", settings.ai_global_calls_per_day, now + timedelta(days=2))]
    with context['factory'].begin() as session:
        # One transaction: either all counters reserve the attempt or none do.
        for key, limit, expiry in sorted(quotas):
            statement = insert(AIBudget).values(key=key, used=1, expires_at=expiry)
            reserved = statement.on_conflict_do_update(index_elements=[AIBudget.key],
                set_={"used": AIBudget.used + 1}, where=AIBudget.used < limit).returning(AIBudget.used)
            if session.scalar(reserved) is None:
                raise AIQuotaExceeded("سقف استفادهٔ هوش مصنوعی رسیده است؛ کمی بعد دوباره تلاش کن.")


def record_token_details(metadata):
    """Only numeric usage details, never prompts, content or credentials."""
    details = _provider_details.get()
    if details is None:
        return
    inp, out = metadata.get('input_token_details') or {}, metadata.get('output_token_details') or {}
    for key, value in [('cached_input_tokens', inp.get('cache_read')),
                       ('cache_write_tokens', inp.get('cache_creation')),
                       ('reasoning_output_tokens', out.get('reasoning'))]:
        details[key] = value if type(value) is int and value >= 0 else None


@contextmanager
def provider_call(purpose, model):
    context = _request.get()
    if context:
        if context["calls"] >= get_settings().ai_max_calls_per_operation:
            event("ai_rejected", error_category="OPERATION_CALL_LIMIT", purpose=purpose)
            raise AIQuotaExceeded("سقف پردازش این درخواست رسیده است؛ درخواست را ساده‌تر کن.")
        context["calls"] += 1
    guard = _call_guard.get()
    if callable(guard):
        guard(purpose, model)
    end_read_transaction()
    if not _slots.acquire(blocking=False):
        event("ai_rejected", error_category="CONCURRENCY_LIMIT", purpose=purpose)
        logger.info(json.dumps(dict(event='ai_rejected', reason='concurrency', purpose=purpose)))
        raise AIQuotaExceeded("هوش مصنوعی در حال پاسخ به درخواست‌های دیگر است؛ کمی بعد دوباره تلاش کن.")
    started = monotonic()
    outcome = dict(status="ok", input_tokens=None, output_tokens=None)
    admitted = False
    details: dict = {}
    extra_token = _provider_details.set(details)
    try:
        if context:
            reserve(context)
        admitted = True
        admissions = _admissions.get()
        if admissions is not None:
            admissions.append(True)
        yield outcome
    except asyncio.CancelledError:
        outcome['status'] = 'cancelled'
        raise
    except AIQuotaExceeded:
        outcome['status'] = 'quota'
        raise
    except Exception as error:
        outcome['status'] = type(error).__name__[:32]
        raise
    finally:
        _slots.release()
        event("ai_call", purpose=purpose, model=model, admitted=admitted, **outcome, **details,
              elapsed_ms=round((monotonic()-started)*1000, 2))
        logger.info(json.dumps(dict(event='ai_call', purpose=purpose, model=model,
            elapsed_ms=round((monotonic()-started)*1000,2), **outcome)))
        observations = _observations.get()
        if observations is not None and len(observations) < _observation_limit.get():
            observations.append(dict(purpose=purpose, model=model, elapsed_ms=round((monotonic()-started)*1000, 2), **outcome, **details))
        _provider_details.reset(extra_token)
        if context:
            try:
                with context['factory'].begin() as session:
                    session.add(AIMetric(id=str(uuid4()), purpose=purpose, model=model,
                        elapsed_ms=(monotonic()-started)*1000, created_at=datetime.now(timezone.utc), **outcome))
            except Exception as error:
                logger.warning("AI metric unavailable type=%s", type(error).__name__)
