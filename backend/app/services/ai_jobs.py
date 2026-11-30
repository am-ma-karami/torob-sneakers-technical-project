"""Short-transaction claims; expensive explanations run after the claim commits."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from app.models.ai import AIJob


class JobUnavailable(ValueError):
    pass


def enqueue(session, owner, payload):
    job = AIJob(id=str(uuid4()), owner=owner, kind="explanation", status="pending",
                payload=payload, expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
    session.add(job)
    session.flush()
    return job.id


def explain(session, owner, identifier):
    from app.services.rag_generation import answer

    now = datetime.now(timezone.utc)
    job = session.scalar(select(AIJob).where(AIJob.id == identifier, AIJob.owner == owner,
        AIJob.kind == "explanation", AIJob.expires_at > now).with_for_update(nowait=True))
    if not job:
        raise JobUnavailable("explanation_expired")
    if job.status == "complete":
        output = job.output
        session.commit()
        return dict(status="complete", response=output)
    if job.status == "running":
        # Do not automatically repeat a potentially charged call after a crashed worker.
        session.commit()
        return dict(status="unavailable" if job.lease_until <= now else "running")
    lease = str(uuid4())
    job.status, job.lease, job.lease_until = "running", lease, now + timedelta(seconds=90)
    parameters = dict(job.payload)
    session.commit()
    output = answer(session, **parameters)
    session.rollback()  # end the evidence read transaction before the publication lock
    job = session.scalar(select(AIJob).where(AIJob.id == identifier, AIJob.owner == owner).with_for_update())
    if not job or job.lease != lease:
        raise JobUnavailable("explanation_superseded")
    job.output, job.status = output, "complete"
    session.commit()
    return dict(status="complete", response=output)
