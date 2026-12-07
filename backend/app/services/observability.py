"""Fail-open telemetry persistence, fail-closed admin visibility. No raw text."""

import json
import logging
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from threading import Lock

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.db.session import connection_options
from app.evaluations.costs import estimate, pricing_snapshot
from app.evaluations.dataset import source_provenance
from app.models.observability import AITrace
from app.repositories import observability as repository
from app.services.observability_alerts import POLICY, assess
from app.services.observability_metrics import DEFINITIONS, summarize


# A small independent pool prevents telemetry from occupying business DB slots.
def telemetry_connection_options(url):
    return connection_options(url) + " -c statement_timeout=750 -c lock_timeout=200"


_engine = create_engine(get_settings().database_url, pool_size=2, max_overflow=0,
    pool_timeout=.25, pool_pre_ping=True,
    connect_args={"connect_timeout": 2, "options": telemetry_connection_options(get_settings().database_url)})
factory = sessionmaker(_engine, expire_on_commit=False)
_lock = Lock()
_health = dict(attempted=0, stored=0, failed=0)
logger = logging.getLogger("rad.observability")


@lru_cache(maxsize=1)
def runtime_version():
    info = source_provenance()
    return {k: info[k] for k in ["code_hash", "commit", "model", "options", "prompt_hash", "evaluator_hash"]}


def quality_runs(session):
    """Only complete, whole-suite runs qualify; a focused pass cannot hide failure."""
    from app.evaluations.dataset import corpus_fingerprint, digest, load_suite, select_cases
    from app.evaluations.schema import SCORE_VERSION
    from app.models.evaluations import EvaluationRun

    suite = load_suite()
    version = runtime_version()
    result: dict[str, dict | None] = {}
    for mode in ["contract", "live"]:
        expected = {c.id for c in select_cases(suite, mode, "all")}
        runs = session.scalars(select(EvaluationRun).where(EvaluationRun.mode == mode,
            EvaluationRun.profile == "all")
            .order_by(EvaluationRun.created_at.desc()))
        run = next((r for r in runs if r.provenance.get("target") == "all" and
                    not r.provenance.get("case_ids") and
                    {c["id"] for c in r.suite_snapshot} == expected and
                    len(r.suite_snapshot) == len(expected) and
                    r.total == len(expected)*r.repetitions), None)
        if run is None:
            result[mode] = None
            continue
        complete = (run.status == "completed" and run.completed == run.total and
                    run.summary.get("selected_cases") == len(expected) and
                    run.summary.get("coverage") == 1 and run.summary.get("gate") in {"pass", "fail"})
        current = (complete and run.code_hash == version["code_hash"] and
                   run.evaluator_hash == version["evaluator_hash"] and
                   run.suite_hash == digest(suite.model_dump()) and
                   all(run.provenance.get(k) == version[k] for k in ["model", "options", "prompt_hash"]) and
                   run.provenance.get("score_version") == SCORE_VERSION)
        if current:
            current = run.corpus_hash == corpus_fingerprint(session)
        result[mode] = dict(id=run.id, score=run.summary.get("quality_score") if complete else None,
            gate=run.summary.get("gate", "incomplete"),
            total=run.total, completed=run.completed, created_at=run.created_at.isoformat(),
            current_version=current, scope="offline_contracts" if mode == "contract" else "model_evaluation")
    return result


def outcome(record):
    for event in reversed(record.get("records", [])):
        if event.get("event") == "ai_outcome":
            return event.get("outcome", "unknown")
    status = record["http_status"]
    return "server_error" if status >= 500 else "rate_limited" if status == 429 else (
        "validation_rejected" if status == 422 else "access_rejected" if status in {401,403} else
        "request_rejected" if status >= 400 else "processed")


def persist(record, *, source="public"):
    if factory is None:
        return
    with _lock:
        _health["attempted"] += 1
    try:
        record = dict(record)
        if len(json.dumps(record, allow_nan=False).encode()) > 100000:
            raise ValueError("trace_size_limit")
        start = datetime.fromisoformat(record["started_at"])
        with factory.begin() as session:
            session.execute(select(func.set_config("lock_timeout", "200ms", True)))
            session.execute(select(func.set_config("statement_timeout", "750ms", True)))
            session.add(AITrace(id=record.pop("id"), parent_trace_id=record.get("parent_trace_id"),
                operation=record["operation"], route=record["route"], http_status=record["http_status"],
                outcome=outcome(record), started_at=start, elapsed_ms=record["elapsed_ms"], source=source,
                provenance=runtime_version(), detail=record,
                expires_at=start+timedelta(days=get_settings().ai_trace_retention_days)))
        with _lock:
            _health["stored"] += 1
    except Exception as error:
        with _lock:
            _health["failed"] += 1
        logger.warning("trace persistence failed type=%s", type(error).__name__)


def public(row, detailed=False):
    result = dict(id=row.id, parent_trace_id=row.parent_trace_id, operation=row.operation,
                  route=row.route, http_status=row.http_status, outcome=row.outcome,
                  started_at=row.started_at.isoformat(), elapsed_ms=row.elapsed_ms,
                  source=row.source, provenance=row.provenance)
    if detailed:
        result.update(row.detail)
        result["id"] = row.id
    return result


def listing(session, hours=24, operation=None, outcome_filter=None, offset=0, *, version_scope="current"):
    if version_scope not in {"current", "all"}:
        raise ValueError("invalid_version_scope")
    runtime = runtime_version() if version_scope == "current" else None
    total, rows, population = repository.window(session, hours, operation, outcome_filter, offset, runtime=runtime)
    # Summary is independent of page number, and never silently computed on a subset.
    if offset:
        _, _, population = repository.window(session, hours, operation, outcome_filter, runtime=runtime)
    complete = len(population) <= 5000
    data = [public(r, True) for r in population] if complete else []
    stats = summarize(data, hours*3600) if complete else None
    calls = [e for r in data for e in r.get("records", []) if e.get("event") == "ai_call" and e.get("admitted") is True]
    pricing = pricing_snapshot(get_settings().metis_model)
    latest = repository.latest_check(session)
    from app.services.observability_checks import public as check_public
    with _lock:
        health = dict(_health)
    quality = quality_runs(session)
    return dict(items=[public(r) for r in rows], total=total, offset=offset, page_size=20,
        hours=hours, version_scope=version_scope, summary=stats, population_complete=complete, definitions=DEFINITIONS,
        alerts=assess(stats, health, complete),
        policy=dict(POLICY, enabled=get_settings().ai_observability_enabled, retention_days=get_settings().ai_trace_retention_days),
        persistence=dict(health, scope="current_process_since_restart"),
        cost=estimate(calls, pricing) if complete else None, current=runtime_version(), quality=quality,
        latest_check=dict(id=latest.id, created_at=latest.created_at.isoformat(), summary=latest.summary,
                          current=check_public(latest)["current"]) if latest else None)


def demo():
    """Explicit synthetic preview. Never inserts traces or contributes to live metrics."""
    from app.services.observability_checks import suite
    cases = {c["id"]: c for c in suite()["cases"]}
    traces = []
    for i, key in enumerate(["known_usage", "no_matches", "invalid_request"], 1):
        row = dict(cases[key]["input"]["traces"][0])
        row.update(id=str(i)*32, parent_trace_id=None, started_at=datetime.now(timezone.utc).isoformat(),
                   route="/api/advisor/turn" if row["operation"] == "advisor" else "/api/search",
                   source="demo", provenance=runtime_version(), root_span_id="a"*16,
                   elapsed_ms=i*240, dropped_events=0, dropped_spans=0,
                   spans=[dict(span_id="b"*16, parent_span_id="a"*16, name="graph_interpret", offset_ms=2,
                               elapsed_ms=110, status="ok", error_category=None),
                          dict(span_id="c"*16, parent_span_id="b"*16, name="intent_extraction", offset_ms=4,
                               elapsed_ms=90, status="ok", error_category=None)])
        traces.append(row)
    return dict(items=traces, demo_traces=traces, total=3, offset=0, page_size=20, hours=24, version_scope="demo",
        alerts=assess(summarize(traces), {}),
        summary=summarize(traces), population_complete=True, definitions=DEFINITIONS,
        policy=dict(POLICY, enabled=True, retention_days=7),
        persistence=dict(attempted=0, stored=0, failed=0, scope="synthetic_not_persisted"),
        cost=dict(amount=None, status="synthetic_not_billed"), current=runtime_version(),
        latest_check=None, quality=dict(contract=None, live=None), demo=True)
