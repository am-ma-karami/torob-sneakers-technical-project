from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.models.ai import AIMetric


def summary(session):
    start = datetime.now(timezone.utc) - timedelta(days=1)
    rows = session.execute(select(AIMetric.purpose, AIMetric.model, AIMetric.status,
        func.count().label('calls'), func.percentile_cont(.5).within_group(AIMetric.elapsed_ms).label('p50_ms'),
        func.percentile_cont(.95).within_group(AIMetric.elapsed_ms).label('p95_ms'),
        func.sum(AIMetric.input_tokens).label('input_tokens'), func.sum(AIMetric.output_tokens).label('output_tokens'))
        .where(AIMetric.created_at >= start).group_by(AIMetric.purpose, AIMetric.model, AIMetric.status))
    return dict(window_hours=24, items=[dict(r._mapping) for r in rows])
