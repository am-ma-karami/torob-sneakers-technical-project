from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.models.observability import AITrace, ObservabilityEvaluation


def window(session, hours, operation=None, outcome=None, offset=0, *, runtime=None):
    now = datetime.now(timezone.utc)
    conditions = [AITrace.started_at >= now-timedelta(hours=hours), AITrace.source == "public", AITrace.expires_at > now]
    if operation:
        conditions.append(AITrace.operation == operation)
    if outcome:
        conditions.append(AITrace.outcome == outcome)
    if runtime:
        for key in ["code_hash", "model", "prompt_hash"]:
            conditions.append(AITrace.provenance[key].astext == runtime[key])
        conditions.append(AITrace.provenance["options"] == runtime["options"])
    query = select(AITrace).where(*conditions).order_by(AITrace.started_at.desc(), AITrace.id)
    total = session.scalar(select(func.count()).select_from(AITrace).where(*conditions)) or 0
    rows = list(session.scalars(query.offset(offset).limit(20)))
    population = list(session.scalars(query.limit(5001))) if offset == 0 else []
    return total, rows, population


def detail(session, identifier):
    row = session.scalar(select(AITrace).where(AITrace.id == identifier, AITrace.expires_at > datetime.now(timezone.utc)))
    if not row:
        return None
    children = list(session.scalars(select(AITrace).where(AITrace.parent_trace_id == identifier,
        AITrace.expires_at > datetime.now(timezone.utc))
        .order_by(AITrace.started_at).limit(30)))
    return row, children


def latest_check(session):
    return session.scalar(select(ObservabilityEvaluation).order_by(ObservabilityEvaluation.created_at.desc()).limit(1))
