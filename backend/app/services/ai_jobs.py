"""Short-transaction claims; expensive explanations run after the claim commits."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import func, select, update

from app.core.observability import event, link_trace, trace
from app.models.ai import AIJob


class JobUnavailable(ValueError):
    pass


def enqueue(session, owner, payload):
    payload = dict(payload)
    current = trace.get()
    if current:
        payload["_trace_link"] = current["id"]
    job = AIJob(id=str(uuid4()), owner=owner, kind="explanation", status="pending",
                payload=payload, expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
    session.add(job)
    session.flush()
    return job.id


def explain(session, owner, identifier):
    from app.services.rag_generation import answer

    now = datetime.now(timezone.utc)
    job = session.scalar(select(AIJob).where(AIJob.id == identifier, AIJob.owner == owner,
        AIJob.kind == "explanation", AIJob.expires_at > now).with_for_update(nowait=True)
        .execution_options(populate_existing=True))
    if not job:
        raise JobUnavailable("explanation_expired")
    link_trace(job.payload.get("_trace_link"))
    event("explanation_state", job_state=job.status)
    if job.status == "complete":
        output = job.output
        session.commit()
        return dict(status="complete", response=output)
    if job.status == "running":
        # Do not automatically repeat a potentially charged call after a crashed worker.
        session.commit()
        return dict(status="unavailable" if not job.lease_until or job.lease_until <= now else "running")
    if job.status != "pending":
        session.commit()
        return dict(status="unavailable")
    lease = str(uuid4())
    job.status, job.lease, job.lease_until = "running", lease, now + timedelta(seconds=90)
    parameters = dict(job.payload)
    parameters.pop("_trace_link", None)
    session.commit()
    try:
        output = answer(session, **parameters)
    except Exception:
        # A failed/uncertain attempt is terminal; polls must not rebill it.
        session.rollback()
        session.execute(select(func.set_config("lock_timeout", "2s", True)))
        session.execute(update(AIJob).where(AIJob.id == identifier, AIJob.owner == owner,
            AIJob.kind == "explanation", AIJob.status == "running", AIJob.lease == lease)
            .values(status="failed"))
        session.commit()
        raise
    session.rollback()  # end the evidence read transaction before the publication lock
    session.execute(select(func.set_config("lock_timeout", "2s", True)))
    job = session.scalar(select(AIJob).where(AIJob.id == identifier, AIJob.owner == owner,
        AIJob.kind == "explanation").with_for_update().execution_options(populate_existing=True))
    now = datetime.now(timezone.utc)
    if (not job or job.lease != lease or job.status != "running" or job.expires_at <= now
            or not job.lease_until or job.lease_until <= now):
        raise JobUnavailable("explanation_superseded")
    job.output, job.status = output, "complete"
    session.commit()
    return dict(status="complete", response=output)
