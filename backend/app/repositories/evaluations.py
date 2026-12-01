"""Evaluation persistence only. Execution and grading live in their own modules."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from app.models.evaluations import EvaluationResult, EvaluationReview, EvaluationRun


def now():
    return datetime.now(timezone.utc)


def recover(session):
    session.execute(
        update(EvaluationRun)
        .where(EvaluationRun.status.in_(["queued", "running"]), EvaluationRun.lease_until < now())
        .values(
            status="interrupted",
            finished_at=now(),
            summary={"gate": "incomplete", "reason": "worker_interrupted_no_automatic_rebilling"},
        )
    )


def claim(session, *, identifier=None, mode=None):
    conditions = [EvaluationRun.status == "queued"]
    if identifier is not None:
        conditions.append(EvaluationRun.id == identifier)
    if mode is not None:
        conditions.append(EvaluationRun.mode == mode)
    row = session.scalar(
        select(EvaluationRun)
        .where(*conditions)
        .order_by(EvaluationRun.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if row:
        row.lease_owner = str(uuid4())
        row.status = "running"
        row.started_at = now()
        row.lease_until = now() + timedelta(seconds=180)
    return row


def rows(session, run_id):
    return list(
        session.scalars(
            select(EvaluationResult)
            .where(EvaluationResult.run_id == run_id)
            .order_by(EvaluationResult.case_id, EvaluationResult.trial)
        )
    )


def result_payload(row):
    return {
        key: getattr(row, key)
        for key in ["case_id", "trial", "status", "elapsed_ms", "checks", "actual", "usage", "reason"]
    }


def run_payload(row, *, snapshot=False):
    data = {
        key: getattr(row, key)
        for key in [
            "id",
            "status",
            "mode",
            "profile",
            "suite_version",
            "suite_hash",
            "evaluator_hash",
            "code_hash",
            "corpus_hash",
            "provenance",
            "repetitions",
            "max_calls",
            "completed",
            "total",
            "cancel_requested",
            "summary",
            "created_at",
            "started_at",
            "finished_at",
            "lease_until",
        ]
    }
    if snapshot:
        data["suite_snapshot"] = row.suite_snapshot
    return data


def review(session, run_id, case_id, trial, reviewer_id, body):
    statement = insert(EvaluationReview).values(
        run_id=run_id,
        case_id=case_id,
        trial=trial,
        reviewer_id=reviewer_id,
        scores=body.model_dump(exclude={"note"}),
        note=body.note,
        updated_at=now(),
    )
    session.execute(
        statement.on_conflict_do_update(
            index_elements=["run_id", "case_id", "trial", "reviewer_id"],
            set_={k: getattr(statement.excluded, k) for k in ["scores", "note", "updated_at"]},
        )
    )
