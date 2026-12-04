"""Execute frozen, manually authored telemetry gold. Never learn labels from output."""

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.core.observability import safe_attributes
from app.evaluations.dataset import digest
from app.evaluations.grading import equivalent
from app.models.observability import ObservabilityEvaluation
from app.services.observability import runtime_version
from app.services.observability_metrics import summarize

GOLD = Path(__file__).resolve().parents[1] / "content/observability/contracts-v2.json"


def suite():
    value = json.loads(GOLD.read_text())
    if value.get("extends"):
        if value["extends"] != "contracts-v1.json":
            raise ValueError("unsupported_gold_baseline")
        baseline = json.loads(GOLD.with_name(value["extends"]).read_text())
        validate(baseline)
        value["baseline_hash"] = digest(baseline)
        value["cases"] = baseline["cases"] + value["cases"]
    validate(value)
    return value


def validate(value):
    if not value.get("cases"):
        raise ValueError("manual_gold_empty")
    ids = set()
    for case in value["cases"]:
        if (case["id"] in ids or not case.get("rationale") or not case.get("expected")
                or case.get("kind", "metrics") not in {"privacy", "metrics", "alerts"}):
            raise ValueError("manual_gold_incomplete")
        ids.add(case["id"])


def evaluate(snapshot):
    validate(snapshot)
    results = []
    for case in snapshot["cases"]:
        inp = case["input"]
        error = None
        try:
            if case.get("kind") == "privacy":
                actual = dict(safe=safe_attributes(inp))
            elif case.get("kind") == "alerts":
                from app.services.observability_alerts import assess
                actual = assess(inp.get("stats"), inp.get("health", {}), inp.get("complete", True))
            else:
                actual = summarize(inp["traces"], inp.get("window_seconds", 86400))
        except Exception as failure:
            error = type(failure).__name__
            actual = dict(evaluation_error=error)
        checks = {}
        for path, expected in case["expected"].items():
            found = actual
            missing = False
            for key in path.split("."):
                if not isinstance(found, dict) or key not in found:
                    missing = True
                    break
                found = found[key]
            checks[path] = error is None and not missing and equivalent(found, expected)
        results.append(dict(id=case["id"], passed=all(checks.values()), checks=checks, actual=actual, error_category=error))
    passed = sum(r["passed"] for r in results)
    return results, dict(passed=passed, total=len(results), score=round(100*passed/len(results), 2),
        gate="pass" if passed == len(results) else "fail", calls=0,
        scope="telemetry_contracts_not_model_accuracy", manual_gold=True,
        independent_human_review=False)


def run(session):
    snapshot = suite()
    results, summary = evaluate(snapshot)
    row = ObservabilityEvaluation(id=str(uuid4()), created_at=datetime.now(timezone.utc),
        suite_hash=digest(snapshot), code_hash=runtime_version()["code_hash"], snapshot=snapshot,
        results=results, summary=summary)
    session.add(row)
    session.commit()
    return public(row)


def public(row):
    return dict(id=row.id, created_at=row.created_at.isoformat(), suite_hash=row.suite_hash,
                code_hash=row.code_hash, snapshot=row.snapshot, results=row.results, summary=row.summary,
                current=row.code_hash == runtime_version()["code_hash"] and row.suite_hash == digest(suite()))
