"""Turn-boundary persistence uses the application's existing SQLAlchemy transaction."""
from sqlalchemy import delete, func, select

from app.models.advisor import AdvisorSession


def find(session, token_hash, *, lock=False, wait=False):
    query = select(AdvisorSession).where(AdvisorSession.token_hash == token_hash)
    if lock:
        if wait:
            # Only finalization waits: competing admissions hold this row briefly.
            # Transaction-local timeout prevents an unbounded database wait.
            session.execute(select(func.set_config("lock_timeout", "2s", True)))
        query = query.with_for_update(nowait=not wait).execution_options(populate_existing=True)
    return session.scalar(query)


def purge_expired(session, now):
    ids = select(AdvisorSession.token_hash).where(AdvisorSession.expires_at <= now).limit(100)
    session.execute(delete(AdvisorSession).where(AdvisorSession.token_hash.in_(ids)))
