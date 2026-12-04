"""Sequential evaluator. Context-local guards prevent hidden calls and cross-request mocks."""

import asyncio
import json
import re
from datetime import timedelta
from threading import Event
from time import perf_counter, sleep, time
from types import SimpleNamespace

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.evaluations.costs import estimate
from app.evaluations.dataset import corpus_fingerprint, source_provenance
from app.evaluations.grading import grade, summarize
from app.evaluations.schema import EvalCase, RunInput
from app.evaluations.targets import MissingPrerequisite, execute, offline_guard
from app.models.evaluations import EvaluationResult, EvaluationRun
from app.repositories import evaluations as repository
from app.services.ai_runtime import AIQuotaExceeded, guard_calls, observe_calls, request_scope

RUNTIME_CODE_HASH = None


def _traced_target(executor, case, session, actual):
    try:
        return executor(case, session)
    except Exception as error:
        identifier = getattr(error, "rad_trace_id", None)
        if isinstance(identifier, str) and re.fullmatch(r"[0-9a-f]{32}", identifier):
            actual["trace_id"] = identifier
        raise


class EvaluationStopped(AIQuotaExceeded):
    pass


class Policy:
    def __init__(self, factory, identifier, limit, stop, owner):
        self.factory = factory
        self.identifier = identifier
        self.limit = limit
        self.stop = stop
        self.admissions = 0
        self.reason = None
        self.owner = owner

    def check(self):
        with self.factory() as session:
            row = session.get(EvaluationRun, self.identifier)
            if self.stop.is_set() or row is None or row.cancel_requested:
                self.reason = "cancelled"
            elif (
                row.status != "running"
                or row.lease_owner != self.owner
                or row.lease_until <= repository.now()
            ):
                self.reason = "lease_lost"
        if self.reason:
            raise EvaluationStopped(self.reason)

    def pace(self, context, predicted_calls):
        """Wait BEFORE measuring the target, without retrying a paid request."""
        from app.models.ai import AIBudget

        limit = context["minute_limit"]
        if predicted_calls > limit:
            raise MissingPrerequisite("evaluation_minute_limit_below_case_requirement")
        started = perf_counter()
        while predicted_calls:
            self.check()
            bucket = int(time()) // 60
            key = f"peer-minute:{context['subject']}:{bucket}"
            with context["factory"]() as session:
                used = session.get(AIBudget, key)
                if used is None or used.used + predicted_calls <= limit:
                    break
            sleep(min(1, max(0.01, (bucket + 1) * 60 - time())))
        return (perf_counter() - started) * 1000

    def guard(self, *args):
        self.check()
        if self.admissions >= self.limit:
            self.reason = "call_budget_exhausted"
            raise EvaluationStopped(self.reason)
        self.admissions += 1


def process(factory, identifier, stop=None, executor=execute):
    stop = stop or Event()
    with factory() as session:
        row = session.get(EvaluationRun, identifier)
        cases = [EvalCase.model_validate(c) for c in row.suite_snapshot]
        mode, rep, max_calls = row.mode, row.repetitions, row.max_calls
        owner = row.lease_owner
        pricing = row.provenance.get("pricing")
        source = source_provenance()
        if source["code_hash"] != row.code_hash or (
            RUNTIME_CODE_HASH and source["code_hash"] != RUNTIME_CODE_HASH
        ):
            row.status = "interrupted"
            row.summary = {"gate": "incomplete", "reason": "source_changed_before_run"}
            row.finished_at = repository.now()
            session.commit()
            return
        initial = corpus_fingerprint(session)
        if row.corpus_hash and row.corpus_hash != initial:
            row.status = "interrupted"
            row.summary = {"gate": "incomplete", "reason": "corpus_changed_before_run", "quality_score": None}
            row.finished_at = repository.now()
            session.commit()
            return
        row.corpus_hash = initial
        session.commit()
    policy = Policy(factory, identifier, max_calls, stop, owner)
    collected: list[dict] = []
    for case in cases:
        for trial in range(1, rep + 1):
            started = perf_counter()
            checks = {}
            actual: dict = {}
            reason = None
            status = "error"
            calls = []
            target_started = None
            target_ms = None
            grading_ms = None
            quota_wait_ms = 0
            stage = "target"
            with factory() as session:
                try:
                    policy.check()
                    with (
                        observe_calls(limit=128) as calls,
                        guard_calls(policy.guard if mode == "live" else offline_guard),
                    ):
                        # Only live calls count against shared application AI quotas.
                        if mode == "live":
                            with request_scope(
                                session,
                                SimpleNamespace(client=SimpleNamespace(host="evaluation-worker"), headers={}),
                                quota_class="evaluation",
                            ) as quota:
                                quota_wait_ms = policy.pace(quota, case.max_calls)
                                target_started = perf_counter()
                                checks, actual = _traced_target(executor, case, session, actual)
                                target_ms = (perf_counter() - target_started) * 1000
                        else:
                            target_started = perf_counter()
                            checks, actual = _traced_target(executor, case, session, actual)
                            target_ms = (perf_counter() - target_started) * 1000
                    stage = "grading"
                    grading_started = perf_counter()
                    checks, actual = grade(case, checks, actual)
                    grading_ms = (perf_counter() - grading_started) * 1000
                    policy.check()
                    if not checks.get("rubric_integrity"):
                        status, reason = "skipped", "inconsistent_evaluator_checks"
                    else:
                        status = "pass" if checks and all(checks.values()) else "fail"
                except EvaluationStopped:
                    status = "skipped"
                    reason = policy.reason
                except MissingPrerequisite as error:
                    status = "skipped"
                    reason = str(error)[:100]
                except AIQuotaExceeded:
                    status = "skipped"
                    reason = "shared_ai_quota_or_capacity"
                except Exception as error:
                    status = "skipped" if stage == "grading" else "error"
                    reason = "evaluator_error" if stage == "grading" else type(error).__name__
                    chain = []
                    cause: BaseException = error
                    for _ in range(4):
                        chain.append(type(cause).__name__)
                        if cause.__cause__ is None:
                            break
                        cause = cause.__cause__
                    actual["diagnostic"] = dict(stage=stage, exception_types=chain)
                finally:
                    if target_started is not None and target_ms is None:
                        target_ms = (perf_counter() - target_started) * 1000
                    session.rollback()
            actual_calls = [c for c in calls if c["status"] != "quota"]
            usage = dict(
                calls=len(actual_calls),
                input_tokens=sum(c.get("input_tokens") or 0 for c in actual_calls),
                output_tokens=sum(c.get("output_tokens") or 0 for c in actual_calls),
                unknown_tokens=sum(
                    c.get("input_tokens") is None or c.get("output_tokens") is None for c in actual_calls
                ),
                records=calls,
            )
            actual["timing"] = {
                key: round(value, 2)
                for key, value in [
                    ("target_ms", target_ms),
                    ("grading_ms", grading_ms),
                    ("quota_wait_ms", quota_wait_ms),
                ]
                if value is not None
            }
            # Restrict stored outputs to bounded synthetic-case data, never provider error strings.
            if len(json.dumps(actual, ensure_ascii=False, default=str)) > 32000:
                actual = {"truncated": True}
                status = "error"
                reason = "evaluation_output_oversized"
            payload = dict(
                case_id=case.id,
                trial=trial,
                status=status,
                elapsed_ms=round((perf_counter() - started) * 1000, 2),
                checks=checks,
                actual=actual,
                usage=usage,
                reason=reason,
            )
            collected.append(payload)
            with factory.begin() as session:
                session.add(EvaluationResult(run_id=identifier, **payload))
                row = session.get(EvaluationRun, identifier)
                if row.status != "running" or row.lease_owner != owner:
                    return
                row.completed = len(collected)
                row.lease_until = repository.now() + timedelta(seconds=180)
                row.summary = summarize(collected, cases, rep)
    with factory() as session:
        changed = (
            corpus_fingerprint(session) != initial or source_provenance()["code_hash"] != source["code_hash"]
        )
        row = session.get(EvaluationRun, identifier)
        if row.status != "running" or row.lease_owner != owner:
            return
        row.summary = summarize(collected, cases, rep)
        if changed:
            row.summary = dict(
                row.summary,
                gate="incomplete",
                quality_score=None,
                reason="source_or_corpus_changed_during_run",
            )
        if policy.reason == "cancelled":
            row.summary = dict(row.summary, gate="incomplete", quality_score=None, reason="cancelled")
        row.status = "cancelled" if policy.reason == "cancelled" else "completed"
        row.finished_at = repository.now()
        row.summary = dict(
            row.summary,
            wall_ms=round((row.finished_at - row.started_at).total_seconds() * 1000, 2),
            cost=estimate([c for result in collected for c in result["usage"].get("records", [])], pricing),
        )
        session.commit()


def run_next(factory=SessionLocal, stop=None, *, identifier=None, mode=None):
    with factory.begin() as session:
        repository.recover(session)
        row = repository.claim(session, identifier=identifier, mode=mode)
        identifier = row.id if row else None
        owner = row.lease_owner if row else None
    if not identifier:
        return False
    try:
        process(factory, identifier, stop)
    except Exception as error:
        with factory.begin() as session:
            row = session.get(EvaluationRun, identifier)
            if row and row.status == "running" and row.lease_owner == owner:
                row.status = "failed"
                row.finished_at = repository.now()
                row.summary = {"gate": "incomplete", "reason": type(error).__name__}
    return True


def auto_contract(factory=SessionLocal):
    from app.evaluations.dataset import digest, load_suite
    from app.services.evaluations import EvalConflict, create

    current = source_provenance()
    with factory() as session:
        exists = session.scalar(
            select(EvaluationRun.id)
            .where(
                EvaluationRun.mode == "contract",
                EvaluationRun.profile == "regression",
                EvaluationRun.code_hash == current["code_hash"],
                EvaluationRun.suite_hash == digest(load_suite().model_dump()),
            )
            .limit(1)
        )
        if not exists:
            try:
                create(session, RunInput(mode="contract", profile="regression"), origin="startup")
            except EvalConflict:
                pass


async def worker_loop():
    global RUNTIME_CODE_HASH
    RUNTIME_CODE_HASH = source_provenance()["code_hash"]
    stop = Event()
    try:
        if get_settings().evaluation_auto_contract:
            await asyncio.to_thread(auto_contract)
        while True:
            await asyncio.to_thread(run_next, stop=stop)
            await asyncio.sleep(2)
    finally:
        stop.set()
