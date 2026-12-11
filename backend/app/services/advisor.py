import hashlib
import json
import logging
import re
import secrets
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from time import monotonic
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import select

from app.core.ai_security import require_safe_context
from app.core.observability import event, timed
from app.models.advisor import AdvisorSession
from app.models.ai import AIJob
from app.repositories import advisor as repository
from app.repositories.recommendations import known_brands
from app.services import advisor_graph

logger = logging.getLogger(__name__)

TTL_SECONDS = 86400
MAX_TURNS = 24
COOKIE = "rad_advisor"


class AdvisorStateConflict(ValueError):
    pass


class AdvisorExpired(ValueError):
    pass


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest() if token and re.fullmatch(r"[A-Za-z0-9_-]{40,64}", token) else None


def public(row, session=None):
    state = row.state
    intent = state["intent"]
    result = deepcopy(state["result"])
    if session is not None and result and result.get('items'):
        from app.services.quality_summary import attach
        attach(session, result['items'])
    return dict(version=row.version, phase=state["phase"], messages=state["messages"],
                question=state["question"], conflicts=state["conflicts"],
                requirements=dict(hard_filters={k: v for k, v in intent["hard_filters"].items()
                    if v is not None and v != [] and v is not False},
                    preferences={k: v for k, v in intent["preferences"].items() if v is not None and v != {}},
                    unsupported_requirements=intent["unsupported_requirements"]),
                result=result, result_at=state.get("result_at"), rag_response=state.get("rag_response"),
                explanation_job_id=state.get("explanation_job_id"),
                purchase_requirements=state.get("purchase_requirements", []),
                expires_at=row.expires_at.astimezone(timezone.utc).isoformat(), turns_remaining=max(0, MAX_TURNS - state["turns"]))


def get_or_create(session, token):
    now = datetime.now(timezone.utc)
    hashed = token_hash(token)
    row = repository.find(session, hashed) if hashed else None
    if row is not None and row.expires_at > now:
        return row, None
    repository.purge_expired(session, now)
    new_token = secrets.token_urlsafe(32)
    row = AdvisorSession(token_hash=token_hash(new_token), version=0, state=advisor_graph.initial_state(guided=True),
                         expires_at=now + timedelta(seconds=TTL_SECONDS))
    session.add(row)
    session.commit()
    return row, new_token


@timed("session_turn")
def turn(session, token, request):
    started = monotonic()
    hashed = token_hash(token)
    row = repository.find(session, hashed, lock=True) if hashed else None
    if row is None or row.expires_at <= datetime.now(timezone.utc):
        raise AdvisorExpired("گفتگو منقضی شده است؛ برای شروع دوباره صفحه را تازه کن.")
    digest = hashlib.sha256(json.dumps(request.model_dump(mode="json"), sort_keys=True).encode()).hexdigest()
    if row.last_request_id == str(request.request_id):
        if digest != row.last_request_digest:
            raise AdvisorStateConflict("شناسهٔ درخواست تکراری با محتوای متفاوت ارسال شده است.")
        return public(row, session)
    if row.version != request.version:
        raise AdvisorStateConflict("گفتگو در تب دیگری تغییر کرده؛ وضعیت تازه شد، درخواستت را دوباره بررسی کن.")
    if request.action != "reset" and row.state["turns"] >= MAX_TURNS:
        raise AdvisorStateConflict("این گفتگو به سقف تعداد پیام رسیده؛ گفتگوی تازه‌ای شروع کن.")
    if request.action == "message":
        require_safe_context(request.message)
    now = datetime.now(timezone.utc)
    operation_id = str(uuid5(NAMESPACE_URL, hashed + str(request.request_id)))
    operation = session.get(AIJob, operation_id)
    if operation:
        if operation.payload.get("digest") != digest:
            raise AdvisorStateConflict("شناسهٔ درخواست تکراری با محتوای متفاوت ارسال شده است.")
        if operation.status == "complete":
            return public(row, session)
        raise AdvisorStateConflict("این پیام قبلاً دریافت شده؛ وضعیت گفتگو را تازه کن.")
    active = session.scalar(select(AIJob.id).where(AIJob.owner == hashed, AIJob.kind == "turn",
        AIJob.status == "running", AIJob.lease_until > now).limit(1))
    if active:
        raise AdvisorStateConflict("پیام قبلی هنوز در حال بررسی است؛ کمی بعد دوباره تلاش کن.")
    lease = str(uuid4())
    operation = AIJob(id=operation_id, owner=hashed, kind="turn", status="running", lease=lease,
        lease_until=now + timedelta(seconds=90), expires_at=row.expires_at,
        payload={"digest": digest, "version": request.version})
    session.add(operation)
    saved = deepcopy(row.state)
    saved["guided"] = True
    session.commit()  # release the row lock BEFORE graph/provider work
    try:
        state = (advisor_graph.initial_state(guided=True) if request.action == "reset" else
                 advisor_graph.run(saved, request.model_dump(mode="json"), session, known_brands(session), owner=hashed))
        if request.action != "reset":
            state["turns"] += 1
        # Any pending explanation is an insert owned by this operation; flush/commit it
        # with the resulting state below. All model calls already completed.
        row = repository.find(session, hashed, lock=True, wait=True)
        operation = session.get(AIJob, operation_id, populate_existing=True)
        if (row is None or row.expires_at <= datetime.now(timezone.utc) or
                row.version != request.version or operation.status != "running" or operation.lease != lease or operation.lease_until <= datetime.now(timezone.utc)):
            raise AdvisorStateConflict("وضعیت گفتگو تغییر کرده؛ نتیجهٔ قدیمی ذخیره نشد.")
        row.state, row.version = state, row.version + 1
        row.last_request_id, row.last_request_digest = str(request.request_id), digest
        operation.status = "complete"
        session.commit()
    except Exception:
        session.rollback()
        operation = session.get(AIJob, operation_id)
        if operation is not None and operation.lease == lease:
            # Failed/uncertain paid operations cannot automatically run again with the same ID.
            operation.status = "failed"
            session.commit()
        raise
    logger.info("advisor action=%s phase=%s turns=%d elapsed_ms=%d", request.action, state["phase"],
                state["turns"], (monotonic() - started) * 1000)
    event("ai_outcome", outcome=state["phase"], phase=state["phase"], action=request.action,
          hard_count=sum(v is not None and v != [] and v is not False for v in state["intent"]["hard_filters"].values()),
          preference_count=sum(v is not None for k, v in state["intent"]["preferences"].items() if k != "priorities"))
    return public(row, session)
