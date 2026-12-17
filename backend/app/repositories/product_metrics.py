"""Aggregated operational buying outcomes, never purchase attribution."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.dialects.postgresql import insert

from app.models.admin import ProductFeedback, ProductOutcome


def save(session, row):
    session.execute(insert(ProductOutcome).values(**row).on_conflict_do_nothing())


def summary(session, now=None):
    now=now or datetime.now(timezone.utc)
    t=ProductOutcome
    final=t.outcome=='result'
    statement=select(t.kind,func.count().label('events'),
        func.sum(case((final,1),else_=0)).label('final_responses'),
        func.sum(case((final & (t.buyable_count>0),1),else_=0)).label('buyable_responses'),
        func.sum(case((final & (t.candidate_count==0),1),else_=0)).label('empty_responses'),
        func.sum(case((t.outcome=='clarification',1),else_=0)).label('clarifications'),
        func.sum(case((final & (t.buyable_count>0) & (t.clarification_count<=3),1),else_=0)).label('buyable_within_three_questions'),
        func.sum(case(((t.outcome=='click') & (t.buyable_count>0),1),else_=0)).label('fresh_offer_clicks'),
        func.percentile_cont(.5).within_group(t.duration_ms).label('p50_ms'),
        func.percentile_cont(.95).within_group(t.duration_ms).label('p95_ms'),
    ).where(t.created_at>=now-timedelta(days=30),t.created_at<=now).group_by(t.kind)
    rows=[dict(r) for r in session.execute(statement).mappings()]
    for r in rows:
        r['buyable_response_rate']=r['buyable_responses']/r['final_responses'] if r['final_responses'] else None
    feedback=dict(session.execute(select(ProductFeedback.category,func.count()).where(ProductFeedback.created_at>=now-timedelta(days=30),ProductFeedback.created_at<=now).group_by(ProductFeedback.category)).all())
    total=feedback.get('helpful',0)+feedback.get('not_helpful',0)
    return dict(window_days=30,channels=rows,feedback=feedback,feedback_sample=total,
                helpful_rate=feedback.get('helpful',0)/total if total else None,
                definition='Server-observed responses with at least one fresh eligible domestic offer. Not human relevance, completed purchase, or revenue. Opt-out/admin traffic excluded.')
