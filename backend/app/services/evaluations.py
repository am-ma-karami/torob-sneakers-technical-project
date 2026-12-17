"""Bounded, persisted experiments with short transactions and explicit provenance."""

from datetime import timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.evaluations.dataset import digest, load_suite, select_cases, source_provenance
from app.evaluations.grading import compare, compatibility
from app.evaluations.schema import SCORE_VERSION
from app.models.evaluations import EvaluationResult, EvaluationReview, EvaluationRun
from app.repositories import evaluations as repository
from app.services.buyer_reviews import summarize


class EvalConflict(ValueError):
    pass


def create(session, request, *, origin="admin"):
    suite = load_suite()
    cases = select_cases(suite, request.mode, request.profile, request.target)
    if request.case_ids is not None:
        requested = set(request.case_ids)
        if not requested <= {c.id for c in cases}:
            raise EvalConflict("شناسه‌های انتخاب‌شده در این مجموعه و حالت وجود ندارند.")
        cases = [c for c in cases if c.id in requested]
    if not cases:
        raise EvalConflict("این بخش نمونه‌ای برای حالت انتخاب‌شده ندارد.")
    if request.baseline_id and not session.get(EvaluationRun, str(request.baseline_id)):
        raise EvalConflict("اجرای مبنای انتخاب‌شده پیدا نشد.")
    provenance = source_provenance()
    from app.evaluations.runner import RUNTIME_CODE_HASH

    if RUNTIME_CODE_HASH and provenance["code_hash"] != RUNTIME_CODE_HASH:
        raise EvalConflict(
            "کد روی دیسک تغییر کرده؛ برای ارزیابی نسخهٔ درست، ابتدا سرور را دوباره راه‌اندازی کن."
        )
    from app.evaluations.costs import pricing_snapshot
    from app.evaluations.dataset import corpus_fingerprint
    from app.evaluations.oracles import freeze

    cases = [c.model_copy(update={"reference": freeze(c, session)}) for c in cases]
    row = EvaluationRun(
        id=str(uuid4()),
        status="queued",
        mode=request.mode,
        profile=request.profile,
        suite_version=suite.version,
        suite_hash=digest(suite.model_dump()),
        evaluator_hash=provenance["evaluator_hash"],
        code_hash=provenance["code_hash"],
        provenance=dict(
            provenance,
            origin=origin,
            target=request.target,
            case_ids=request.case_ids,
            score_version=SCORE_VERSION,
            pricing=pricing_snapshot(provenance["model"]),
            cache_policy="fresh_llm_process_local_encoder_cache",
            baseline_id=str(request.baseline_id) if request.baseline_id else None,
        ),
        corpus_hash=corpus_fingerprint(session),
        suite_snapshot=[c.model_dump() for c in cases],
        repetitions=request.repetitions,
        max_calls=request.max_calls,
        total=len(cases) * request.repetitions,
        completed=0,
        cancel_requested=False,
        summary={},
        created_at=repository.now(),
        lease_until=repository.now() + timedelta(minutes=10),
    )
    if request.baseline_id:
        baseline = session.get(EvaluationRun, str(request.baseline_id))
        proposed = repository.run_payload(row, snapshot=True)
        proposed.update(status="completed", summary={"coverage": 1})
        reasons = compatibility(proposed, repository.run_payload(baseline, snapshot=True))
        if reasons:
            raise EvalConflict(
                "مبنای انتخاب‌شده سازگار نیست؛ مبنای خودکار را انتخاب کن. " + ", ".join(reasons)
            )
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise EvalConflict("یک ارزیابی در صف یا در حال اجراست؛ همان اجرا را دنبال کن.") from None
    return repository.run_payload(row)


def detail(session, identifier, baseline_id=None):
    row = session.get(EvaluationRun, identifier)
    if not row:
        return None
    data = repository.run_payload(row, snapshot=True)
    data["results"] = [repository.result_payload(r) for r in repository.rows(session, identifier)]
    data["reviews"] = [
        dict(case_id=r.case_id, trial=r.trial, scores=r.scores, note=r.note, updated_at=r.updated_at)
        for r in session.scalars(select(EvaluationReview).where(EvaluationReview.run_id == identifier))
    ]
    data["buyer_review"] = summarize(data["reviews"], data["results"])
    candidates = list(
        session.scalars(
            select(EvaluationRun)
            .where(EvaluationRun.created_at < row.created_at, EvaluationRun.status == "completed")
            .order_by(EvaluationRun.created_at.desc())
            .limit(100)
        )
    )
    baseline_id = baseline_id or row.provenance.get("baseline_id")
    baseline = (
        session.get(EvaluationRun, baseline_id)
        if baseline_id
        else next(
            (b for b in candidates if not compatibility(data, repository.run_payload(b, snapshot=True))), None
        )
    )
    data["comparison"] = (
        compare(
            data,
            repository.run_payload(baseline, snapshot=True),
            data["results"],
            [repository.result_payload(r) for r in repository.rows(session, baseline.id)],
        )
        if baseline
        else dict(comparable=False, reasons=["no_compatible_baseline"])
    )
    return data


def cancel(session, identifier):
    row = session.get(EvaluationRun, identifier)
    if row is None:
        return False
    if row.status in ["queued", "running"]:
        row.cancel_requested = True
        session.commit()
    return True


def save_review(session, identifier, case_id, trial, reviewer_id, body):
    result = session.get(EvaluationResult, (identifier, case_id, trial))
    if result is None:
        return False
    repository.review(session, identifier, case_id, trial, reviewer_id, body)
    session.commit()
    return True
