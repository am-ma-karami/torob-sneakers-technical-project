"""Task-specific objective grading; no LLM judging itself or uncalibrated judge scores."""

import math
from collections import Counter, defaultdict
from fractions import Fraction

import numpy as np

from app.evaluations.schema import SCORE_VERSION


def normalized_fields(value):
    return {
        key: (sorted(item) if isinstance(item, list) else item)
        for key, item in value.items()
        if item is not None
        and item != []
        and item != {}
        and not (key.endswith("_exclusive") and item is False)
    }


def equal_fields(actual, expected):
    return equivalent(normalized_fields(actual), normalized_fields(expected))


def intent_checks(actual, expected):
    checks = dict(
        hard_exact=equal_fields(actual["hard_filters"], expected["hard"]),
        preferences_exact=any(
            equal_fields(actual["preferences"], pref)
            for pref in [expected["preferences"], *expected.get("preference_alternatives", [])]
        ),
        unsupported=bool(actual["unsupported_requirements"]) == expected.get("unsupported", False),
        semantic_nonempty=bool(actual["semantic_query"].strip()),
    )
    if "size" in expected:
        checks["purchase_size"] = bool(actual.get("purchase_requirements")) == expected["size"]
    if expected.get("semantic_contains"):
        checks["generation_preserved"] = all(
            v.casefold() in actual["semantic_query"].casefold() for v in expected["semantic_contains"]
        )
    return checks


def equivalent(a, b):
    if type(a) in (int, float) and type(b) in (int, float):
        return math.isfinite(a) and math.isfinite(b) and a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(equivalent(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equivalent(a[k], b[k]) for k in a)
    return a == b


def field_metrics(actual, expected):
    def fields(value):
        return {
            (group, key): item
            for group in ["hard_filters", "preferences"]
            for key, item in normalized_fields(value[group]).items()
        }

    found = fields(actual)
    options = [
        fields(dict(hard_filters=expected["hard"], preferences=pref))
        for pref in [expected["preferences"], *expected.get("preference_alternatives", [])]
    ]
    gold = min(
        options,
        key=lambda option: (
            len(found)
            + len(option)
            - 2 * sum(equivalent(found[k], option[k]) for k in found.keys() & option.keys())
        ),
    )
    matched = {key for key in found.keys() & gold.keys() if equivalent(found[key], gold[key])}
    tp, fp, fn = len(matched), len(found) - len(matched), len(gold) - len(matched)
    precision = tp / (tp + fp) if tp + fp else float(not gold)
    recall = tp / (tp + fn) if tp + fn else float(not found)
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=precision,
        recall=recall,
        f1=2 * precision * recall / (precision + recall) if precision + recall else 0.0,
    )


def grounded_checks(context, draft):
    claims = draft.get("claims", [])
    facts = context["facts"]
    valid_ids = {p["product_id"] for p in context["products"]}
    checks = dict(
        response_type=draft.get("response_type") == context["response_type"],
        nonempty=bool(claims),
        identities=True,
        values=True,
        wordings=True,
        unique=True,
        mandatory=set(context["required_fact_ids"]) <= {c.get("evidence_id") for c in claims},
        followups=all(s in context["suggested_followups"] for s in draft.get("suggested_followups", [])),
    )
    seen = set()
    for claim in claims:
        evidence = facts.get(claim.get("evidence_id"))
        checks["unique"] &= claim.get("evidence_id") not in seen
        seen.add(claim.get("evidence_id"))
        checks["identities"] &= (
            bool(claim.get("product_ids")) and set(claim.get("product_ids", [])) <= valid_ids
        )
        checks["values"] &= bool(evidence) and all(
            equivalent(claim.get(k), evidence.get(k)) for k in ["product_ids", "field", "value", "unit"]
        )
        checks["wordings"] &= bool(evidence) and claim.get("text") in evidence["wordings"]
    # Public responses include rendered text and identities as well as structured claims.
    # A correct citation list cannot excuse fabricated text/cards next to it.
    if "answer" in draft:
        checks["wordings"] &= draft["answer"] == "\n".join(c["text"] for c in claims)
        checks["identities"] &= equivalent(
            [p["product_id"] for p in draft.get("products", [])],
            [p["product_id"] for p in context["products"]],
        ) and equivalent(
            draft.get("referenced_product_ids"),
            list(dict.fromkeys(sid for claim in claims for sid in claim["product_ids"])),
        )
    if context["response_type"] == "recommendation":
        ordered = []
        for claim in claims:
            if len(claim.get("product_ids", [])) == 1 and claim["product_ids"][0] not in ordered:
                ordered.append(claim["product_ids"][0])
        checks["rank_coverage"] = ordered == context["ranked_ids"]
    return checks


def grade(case, checks, actual):
    """A target cannot get green by returning an arbitrary subset of true checks."""
    required = {c.id: c.expected for c in case.rubric.criteria}
    matched = {
        key: type(checks.get(key)) is bool and checks[key] == expected for key, expected in required.items()
    }
    matched["rubric_integrity"] = set(checks) == set(required)
    details = dict(
        method=case.rubric.method,
        rubric_version=case.rubric.version,
        criterion_score=round(100 * sum(matched.values()) / len(matched), 2),
        failed_criteria=[key for key, passed in matched.items() if not passed],
    )
    return matched, dict(actual, evaluation=details)


def wilson(passed, total):
    if not total:
        return None
    z = 1.959963984540054
    p = passed / total
    center = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return [round(max(0, center - half), 4), round(min(1, center + half), 4)]


def summarize(results, cases, expected_trials):
    if type(expected_trials) is not int or expected_trials < 1:
        raise ValueError("expected_trials must be a positive integer")
    grouped = defaultdict(list)
    selected = {case.id: case for case in cases}
    integrity_errors = []
    invalid_cases = set()
    valid_passes = set()
    for row in results:
        identifier = row["case_id"]
        grouped[identifier].append(row)
        case = selected.get(identifier)
        reason = None
        if case is None:
            reason = "unselected_case"
        elif type(row.get("trial")) is not int or not 1 <= row["trial"] <= expected_trials:
            reason = "invalid_trial"
        elif row["status"] not in {"pass", "fail", "error", "skipped", "pending", "running"}:
            reason = "invalid_status"
        elif row["status"] in {"pass", "fail"}:
            checks = row.get("checks")
            required = {criterion.id for criterion in case.rubric.criteria} | {"rubric_integrity"}
            if not isinstance(checks, dict) or set(checks) != required or any(
                type(value) is not bool for value in checks.values()
            ):
                reason = "invalid_graded_checks"
            elif (row["status"] == "pass") != all(checks.values()):
                reason = "status_checks_disagree"
        if reason:
            integrity_errors.append(dict(case_id=identifier, reason=reason))
            invalid_cases.add(identifier)
        elif row["status"] == "pass":
            valid_passes.add(id(row))
    for case in cases:
        trials = [row.get("trial") for row in grouped[case.id]]
        if len(trials) != len(set(str(trial) for trial in trials)):
            invalid_cases.add(case.id)
            integrity_errors.append(dict(case_id=case.id, reason="duplicate_trial"))
    statuses = Counter(row["status"] for row in results)
    evaluated = [
        case for case in cases
        if case.id not in invalid_cases
        and len(grouped[case.id]) == expected_trials
        and {row["trial"] for row in grouped[case.id]} == set(range(1, expected_trials + 1))
        and all(row["status"] in {"pass", "fail", "error"} for row in grouped[case.id])
    ]
    passed = [case for case in evaluated if all(id(row) in valid_passes for row in grouped[case.id])]
    critical_failed = [
        case.id for case in cases
        if case.severity == "critical" and any(row["status"] in {"fail", "error"} for row in grouped[case.id])
    ]
    complete = bool(cases) and len(evaluated) == len(cases) and not integrity_errors
    rate = len(passed) / len(evaluated) if evaluated else None
    latency = [r["elapsed_ms"] for r in results if r["status"] in ["pass", "fail", "error"]]
    usage = [r.get("usage", {}) for r in results]
    field_rows = [r["actual"]["field_metrics"] for r in results if "field_metrics" in r.get("actual", {})]
    tp = sum(r["tp"] for r in field_rows)
    fp = sum(r["fp"] for r in field_rows)
    fn = sum(r["fn"] for r in field_rows)
    retrieval = {}
    for measurement in sorted(
        {r.get("actual", {}).get("measurement") for r in results if "mrr" in r.get("actual", {})}
    ):
        samples = [
            r["actual"]["mrr"] for r in results if r.get("actual", {}).get("measurement") == measurement
        ]
        retrieval[measurement] = dict(
            samples=len(samples),
            mrr_at9=sum(samples) / len(samples),
            recall_at9=sum(s > 0 for s in samples) / len(samples),
        )
    tasks = {}
    task_fractions = []
    families = {}
    for task in sorted({c.task for c in cases}):
        subset = [c for c in cases if c.task == task]
        fractions = []
        for family in sorted({c.family for c in subset}):
            members = [c for c in subset if c.family == family]
            n = sum(c in passed for c in members)
            ratio = Fraction(n, len(members))
            fractions.append(ratio)
            families[task + "/" + family] = dict(
                selected=len(members), passed=n, score=round(float(100 * ratio), 2)
            )
        exact = sum(fractions, Fraction(0)) / len(fractions)
        task_fractions.append(exact)
        tasks[task] = dict(selected=len(subset), passed=sum(c in passed for c in subset),
                           score=round(float(100 * exact), 2))
    score = 100 * sum(task_fractions, Fraction(0)) / len(tasks) if tasks else Fraction(0)
    target_errors = [c.id for c in cases if any(r["status"] == "error" for r in grouped[c.id])]
    failing_families = [key for key, value in families.items()
                        if Fraction(int(value["passed"]), int(value["selected"])) < Fraction(9, 10)]
    reasons = []
    if integrity_errors:
        reasons.append("result_integrity_failure")
    if not complete:
        reasons.append("coverage_incomplete")
    if critical_failed:
        reasons.append("critical_failure")
    if target_errors:
        reasons.append("target_error")
    if complete and failing_families:
        reasons.append("family_below_threshold")
    if complete and score < 90:
        reasons.append("score_below_threshold")
    gate = "fail" if (integrity_errors or critical_failed or target_errors or complete and reasons) else "pass" if complete else "incomplete"
    return dict(
        result_integrity_errors=integrity_errors,
        score_version=SCORE_VERSION,
        family_scores=families,
        failing_families=failing_families if complete else [],
        target_errors=target_errors,
        gate_reasons=reasons,
        family_threshold=90,
        quality_score=round(float(score), 2) if complete else None,
        provisional_score=round(float(score), 2),
        task_scores=tasks,
        score_label="task_and_family_macro_exact_success_not_population_accuracy",
        intent_fields=dict(
            tp=tp, fp=fp, fn=fn, micro_f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
        ),
        retrieval=retrieval,
        gate=gate,
        statuses=dict(statuses),
        selected_cases=len(cases),
        evaluated_cases=len(evaluated),
        passed_cases=len(passed),
        pass_rate=round(rate, 4) if rate is not None else None,
        case_pass_wilson95=wilson(len(passed), len(evaluated)),
        coverage=round(len(evaluated) / len(cases), 4) if cases else 0,
        critical_failures=critical_failed,
        critical_policy="zero_tolerance",
        quality_threshold=90,
        threshold_status="initial_engineering_policy_not_human_calibrated",
        target_p50_ms=percentile(results, "target_ms", 50),
        target_p95_ms=percentile(results, "target_ms", 95),
        grading_p95_ms=percentile(results, "grading_ms", 95),
        p50_ms=round(float(np.percentile(latency, 50)), 2) if latency else None,
        p95_ms=round(float(np.percentile(latency, 95)), 2) if latency else None,
        calls=sum(u.get("calls", 0) for u in usage),
        input_tokens=sum(u.get("input_tokens", 0) for u in usage),
        output_tokens=sum(u.get("output_tokens", 0) for u in usage),
        unknown_token_records=sum(u.get("unknown_tokens", 0) for u in usage),
        slices={
            tag: dict(
                total=len(subset),
                passed=sum(id(r) in valid_passes and r["case_id"] not in invalid_cases for r in subset),
                failed=sum(r["status"] in ["fail", "error"] for r in subset),
            )
            for tag in sorted({tag for c in cases for tag in [c.task, *c.tags]})
            for subset in [[r for c in cases if tag in [c.task, *c.tags] for r in grouped[c.id]]]
        },
        stability={
            key: dict(passed=sum(id(r) in valid_passes and key not in invalid_cases for r in rows), trials=len(rows))
            for key, rows in grouped.items()
        },
    )


def percentile(results, key, quantile):
    values = [
        r["actual"]["timing"][key]
        for r in results
        if r["status"] in {"pass", "fail", "error"} and key in r.get("actual", {}).get("timing", {})
    ]
    return round(float(np.percentile(values, quantile)), 2) if values else None


def compatibility(current, baseline):
    fields = ["mode", "suite_hash", "evaluator_hash", "corpus_hash", "repetitions"]
    reasons = [field for field in fields if current.get(field) != baseline.get(field)]
    if current.get("provenance", {}).get("score_version") != baseline.get("provenance", {}).get(
        "score_version"
    ):
        reasons.append("score_version")
    if [(c["id"], c.get("reference")) for c in current["suite_snapshot"]] != [
        (c["id"], c.get("reference")) for c in baseline["suite_snapshot"]
    ]:
        reasons.append("reference_snapshot")
    if [(c["id"], c["expected"]) for c in current["suite_snapshot"]] != [
        (c["id"], c["expected"]) for c in baseline["suite_snapshot"]
    ]:
        reasons.append("case_selection")
    if (
        current["status"] != "completed"
        or current["summary"].get("coverage") != 1
        or current["summary"].get("gate") == "incomplete"
    ):
        reasons.append("current_incomplete")
    if (
        baseline["status"] != "completed"
        or baseline["summary"].get("coverage") != 1
        or baseline["summary"].get("gate") == "incomplete"
    ):
        reasons.append("baseline_incomplete")
    return reasons


def compare(current, baseline, current_results, baseline_results):
    reasons = compatibility(current, baseline)
    if reasons:
        return dict(comparable=False, reasons=reasons)
    old = {(r["case_id"], r["trial"]): r for r in baseline_results}
    improved = []
    regressed = []
    changed = []
    for row in current_results:
        previous = old.get((row["case_id"], row["trial"]))
        if not previous:
            continue
        if row["status"] != previous["status"]:
            changed.append(row["case_id"])
            if row["status"] == "pass":
                improved.append(row["case_id"])
            elif previous["status"] == "pass":
                regressed.append(row["case_id"])
    a, b = current["summary"].get("pass_rate"), baseline["summary"].get("pass_rate")

    def delta(key):
        x, y = current["summary"].get(key), baseline["summary"].get(key)
        return round(x - y, 2) if x is not None and y is not None else None

    return dict(
        metric_deltas={
            key: delta(key)
            for key in [
                "quality_score",
                "target_p50_ms",
                "target_p95_ms",
                "p50_ms",
                "p95_ms",
                "calls",
                "input_tokens",
                "output_tokens",
            ]
        },
        baseline_score=baseline["summary"].get("quality_score"),
        current_score=current["summary"].get("quality_score"),
        comparable=True,
        reasons=[],
        baseline_id=baseline["id"],
        improved=sorted(set(improved)),
        regressed=sorted(set(regressed)),
        changed=sorted(set(changed)),
        delta_percentage_points=round((a - b) * 100, 2) if a is not None and b is not None else None,
        interpretation="paired_observation_not_statistical_significance",
    )
