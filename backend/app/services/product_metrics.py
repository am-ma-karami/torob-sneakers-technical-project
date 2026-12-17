"""Best-effort server events derived from actual catalog IDs and offers."""
import logging
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError

from app.core.admin_auth import current_admin, digest
from app.core.retailer_evidence import assess
from app.repositories import dataset_evidence
from app.repositories.product_metrics import save
from app.services.analytics import opted_out, visitor_cookie


def record(session, request, response, items, *, kind, duration_ms=0, operation=None,
           outcome='result', clarification_count=None, offer_key=None):
    if opted_out(request) or current_admin(session,request) is not None:
        return
    try:
        with session.begin_nested():
            visitor=visitor_cookie(request,response)
            ids={x.get('product_id',x.get('shoe_id')) for x in items if type(x.get('product_id',x.get('shoe_id'))) is int}
            ids=set(sorted(ids)[:48])
            rows=dataset_evidence.domestic_rows(session,list(ids)) if ids else []
            now=datetime.now(timezone.utc)
            valid={r.shoe_id for r in rows if (offer_key is None or r.key==offer_key) and assess(r,now)['eligible_snapshot']}
            save(session,dict(id=digest(operation or str(uuid4())),visitor_hash=visitor,kind=kind,
                              outcome=outcome,candidate_count=len(ids),buyable_count=len(valid),
                              duration_ms=max(0,int(duration_ms)),clarification_count=clarification_count,
                              created_at=now))
        session.commit()
    except SQLAlchemyError as error:
        session.rollback()
        logging.getLogger('rad').warning('Product metrics unavailable type=%s',type(error).__name__)


def feedback(session,request,response,body):
    from fastapi import HTTPException
    from sqlalchemy.dialects.postgresql import insert

    from app.models.admin import ProductFeedback
    from app.models.catalog import Offer, Shoe
    if opted_out(request) or current_admin(session,request) is not None:
        return dict(recorded=False)
    if body.shoe_id is not None and session.get(Shoe,body.shoe_id) is None:
        raise HTTPException(404,'مدل پیدا نشد')
    if body.offer_key is not None and session.get(Offer,(body.shoe_id,body.offer_key)) is None:
        raise HTTPException(404,'پیشنهاد پیدا نشد')
    visitor=visitor_cookie(request,response)
    now=datetime.now(timezone.utc)
    family='helpfulness' if body.category in {'helpful','not_helpful'} else body.category
    identity=digest(f'{visitor}:{now.date()}:{family}:{body.shoe_id}:{body.offer_key}')
    try:
        with session.begin_nested():
            session.execute(insert(ProductFeedback).values(id=identity,visitor_hash=visitor,category=body.category,
                            shoe_id=body.shoe_id,offer_key=body.offer_key,created_at=now).on_conflict_do_update(
                                index_elements=['id'],set_={'category':body.category}))
        session.commit()
        return dict(recorded=True)
    except SQLAlchemyError as error:
        session.rollback()
        logging.getLogger('rad').warning('Feedback unavailable type=%s',type(error).__name__)
        raise HTTPException(503,'ثبت بازخورد فعلاً ممکن نیست؛ دوباره تلاش کن.') from None
