from datetime import timedelta

import pytest
from app.admin import create_user
from app.evaluations.dataset import load_suite, select_cases, source_provenance
from app.evaluations.grading import compare, summarize
from app.evaluations.runner import run_next
from app.evaluations.schema import EvalSuite, RunInput
from app.models.evaluations import EvaluationRun
from app.repositories import evaluations as repo
from app.services import evaluations
from sqlalchemy.orm import sessionmaker


def summary_row(case, *, status="pass", trial=1, **values):
    checks = {criterion.id: True for criterion in case.rubric.criteria}
    checks["rubric_integrity"] = True
    if status == "fail":
        checks[case.rubric.criteria[0].id] = False
    return dict(case_id=case.id, trial=trial, status=status, elapsed_ms=values.pop("elapsed_ms", 1),
                usage=values.pop("usage", {}), checks=checks if status != "error" else {}, **values)


@pytest.fixture
def operator(client, store):
    create_user(store[0], "eval-admin", "synthetic-test-password")
    store[0].commit()
    response = client.post(
        "/api/admin/login", json={"username": "eval-admin", "password": "synthetic-test-password"}
    )
    assert response.status_code == 200
    return client, response.json()["csrf_token"]


def test_dataset_integrity_and_explicit_live_budget():
    suite = load_suite()
    assert len(suite.cases) >= 100
    assert sum(c.max_calls for c in select_cases(suite, "live", "smoke")) == 10
    assert all(c.review_status == "needs_human_review" for c in suite.cases)
    assert select_cases(suite, "live", "holdout")
    with pytest.raises(ValueError):
        RunInput(mode="live", max_calls=0)
    with pytest.raises(ValueError):
        RunInput(mode="contract", max_calls=1)
    duplicate = suite.model_dump()
    duplicate["cases"].append(duplicate["cases"][0])
    with pytest.raises(ValueError):
        EvalSuite.model_validate(duplicate)
    leaked = suite.model_dump()
    leaked["cases"][1]["family"] = leaked["cases"][0]["family"]
    leaked["cases"][1]["split"] = "holdout"
    with pytest.raises(ValueError):
        EvalSuite.model_validate(leaked)


def test_source_fingerprint_tracks_actual_code_and_no_secrets():
    source = source_provenance()
    assert len(source["code_hash"]) == 64 and len(source["prompt_hash"]) == 64
    assert source["code_hash"] != source["evaluator_hash"]
    assert "api_key" not in source and "database_url" not in source


def test_full_contract_run_calls_no_provider_and_persists_cases(store, monkeypatch):
    # A global test double would conceal accidental paid calls; explicit call guards must prevent them.
    from app.services import llm

    monkeypatch.setattr(
        llm, "structured", lambda *args: (_ for _ in ()).throw(AssertionError("unexpected provider target"))
    )
    created = evaluations.create(store[0], RunInput(mode="contract", profile="all"))
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    assert run_next(factory)
    store[0].expire_all()
    result = evaluations.detail(store[0], created["id"])
    assert result["status"] == "completed"
    assert len(result["results"]) == len(select_cases(load_suite(), "contract", "all"))
    assert result["summary"]["calls"] == 0
    failures = [
        (r["case_id"], r["status"], r["checks"], r["reason"])
        for r in result["results"]
        if r["status"] != "pass"
    ]
    assert not failures, failures


def test_admin_evaluation_auth_csrf_and_queue_uniqueness(operator):
    client, csrf = operator
    assert client.get("/api/admin/evaluations/suite").status_code == 200
    assert client.post("/api/admin/evaluations/runs", json={}).status_code == 403
    first = client.post("/api/admin/evaluations/runs", json={}, headers={"X-CSRF-Token": csrf})
    assert first.status_code == 202
    assert (
        client.post("/api/admin/evaluations/runs", json={}, headers={"X-CSRF-Token": csrf}).status_code == 409
    )
    assert client.get("/api/admin/evaluations/runs/" + first.json()["id"]).status_code == 200
    listing = client.get("/api/admin/evaluations/runs?limit=1&offset=1").json()
    assert listing["items"] == [] and listing["total"] == 1
    assert listing["active_id"] == first.json()["id"]
    assert client.get("/api/admin/evaluations/runs?offset=-1").status_code == 422
    assert (
        client.post(
            "/api/admin/evaluations/runs/" + first.json()["id"] + "/cancel",
            json={},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 204
    )


def test_public_cannot_read_evaluations(client):
    for path in ["/suite", "/runs"]:
        response = client.get("/api/admin/evaluations" + path)
        assert response.status_code == 401 and response.headers["cache-control"] == "no-store"


def test_skips_and_critical_failures_cannot_be_averaged_away():
    cases = select_cases(load_suite(), "contract", "smoke")[:2]
    result = summarize([summary_row(cases[0])], cases, 1)
    assert result["gate"] == "incomplete" and result["coverage"] == 0.5
    result = summarize(
        [
            summary_row(c, status="fail" if i == 0 else "pass")
            for i, c in enumerate(cases)
        ],
        cases,
        1,
    )
    assert result["gate"] == "fail" and result["critical_failures"]


def test_budget_exhaustion_and_cancel_are_incomplete_without_paid_calls(store):
    from app.evaluations.runner import process
    from app.services.ai_runtime import _call_guard

    created = evaluations.create(store[0], RunInput(mode="live", profile="smoke", max_calls=1))
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    with factory.begin() as session:
        claimed = repo.claim(session)
        assert claimed.id == created["id"]

    def synthetic_target(case, session):
        _call_guard.get()("synthetic", "mock")
        return {c.id: True for c in case.rubric.criteria}, {"synthetic": True}

    process(factory, created["id"], executor=synthetic_target)
    store[0].expire_all()
    result = evaluations.detail(store[0], created["id"])
    assert result["summary"]["gate"] == "incomplete"
    assert sum(r["status"] == "pass" for r in result["results"]) == 1
    assert any(r["reason"] == "call_budget_exhausted" for r in result["results"])
    assert result["summary"]["calls"] == 0  # synthetic guard probes never called the model
    next_run = evaluations.create(store[0], RunInput())
    evaluations.cancel(store[0], next_run["id"])
    assert run_next(factory)
    store[0].expire_all()
    cancelled = evaluations.detail(store[0], next_run["id"])
    assert cancelled["status"] == "cancelled" and cancelled["summary"]["gate"] == "incomplete"


def test_expired_run_not_rebilled_and_does_not_hold_queue_slot(store):
    created = evaluations.create(store[0], RunInput())
    row = store[0].get(EvaluationRun, created["id"])
    row.status = "running"
    row.lease_until = repo.now() - timedelta(seconds=1)
    store[0].commit()
    repo.recover(store[0])
    store[0].commit()
    store[0].expire_all()
    assert store[0].get(EvaluationRun, created["id"]).status == "interrupted"
    assert evaluations.create(store[0], RunInput())["status"] == "queued"


def test_comparison_requires_frozen_case_and_corpus_compatibility():
    from copy import deepcopy

    base = dict(
        id="base",
        status="completed",
        mode="live",
        suite_hash="suite",
        evaluator_hash="grader",
        corpus_hash="corpus",
        repetitions=1,
        suite_snapshot=[{"id": "one", "expected": {"ok": True}}],
        summary={"coverage": 1, "pass_rate": 0.9},
    )
    current = deepcopy(base)
    current["id"] = "current"
    current["summary"]["pass_rate"] = 1
    comparison = compare(
        current,
        base,
        [{"case_id": "one", "trial": 1, "status": "pass"}],
        [{"case_id": "one", "trial": 1, "status": "fail"}],
    )
    assert comparison["comparable"] and comparison["improved"] == ["one"]
    for field in ["suite_hash", "evaluator_hash", "corpus_hash", "mode", "repetitions"]:
        changed = deepcopy(current)
        changed[field] = "different"
        assert not compare(changed, base, [], [])["comparable"]
    current["summary"]["coverage"] = 0.5
    assert not compare(current, base, [], [])["comparable"]
    current["summary"].update(coverage=1, gate="incomplete", reason="source_changed")
    assert not compare(current, base, [], [])["comparable"]


def test_independent_graders_reject_boolean_numbers_and_empty_retrieval(store, monkeypatch):
    from app.evaluations.grading import equivalent
    from app.evaluations.targets import execute

    assert not equivalent(True, 1) and equivalent(1, 1.0) and not equivalent(float("nan"), float("nan"))
    case = next(c for c in load_suite().cases if c.id == "retrieval_sql_0")
    monkeypatch.setattr(
        "app.evaluations.targets.recommendations.search", lambda *a, **kw: {"items": [], "eligible_count": 0}
    )
    checks, _ = execute(case, store[0])
    assert not checks["eligible_count"] and not checks["result_count"]


def test_human_review_is_separate_from_automatic_grade(operator, store):
    client, csrf = operator
    created = evaluations.create(store[0], RunInput())
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    assert run_next(factory)
    store[0].expire_all()
    data = evaluations.detail(store[0], created["id"])
    result = data["results"][0]
    path = f"/api/admin/evaluations/runs/{created['id']}/reviews/{result['case_id']}/1"
    body = dict(verdict="reject", relevance=1, faithfulness=2, helpfulness=1, note="Synthetic test review", top3_relevant=False, buyable=None, within_three_questions=True)
    assert client.post(path, json=body).status_code == 403
    assert client.post(path, json=body, headers={"X-CSRF-Token": csrf}).status_code == 204
    updated = client.get("/api/admin/evaluations/runs/" + created["id"]).json()
    assert updated["reviews"][0]["scores"]["verdict"] == "reject"
    assert updated["buyer_review"]["metrics"]["top3_relevant"]["rate"] == 0
    assert updated["buyer_review"]["metrics"]["buyable"]["rate"] is None
    assert updated["summary"]["gate"] == data["summary"]["gate"]


def test_runtime_edition_requires_restart_after_code_change(store, monkeypatch):
    monkeypatch.setattr("app.evaluations.runner.RUNTIME_CODE_HASH", "different-running-code")
    with pytest.raises(evaluations.EvalConflict, match="سرور"):
        evaluations.create(store[0], RunInput())


def test_worker_guard_is_context_local_and_blocks_before_network():
    from contextvars import Context

    from app.services.ai_runtime import _call_guard, guard_calls, provider_call

    class SyntheticStop(Exception):
        pass

    def stop(*args):
        raise SyntheticStop("no network")

    with guard_calls(stop):
        with pytest.raises(SyntheticStop):
            with provider_call("unit", "mock"):
                pytest.fail("guard was ignored")
        assert Context().run(_call_guard.get) is None


def test_eval_quota_is_separate_but_keeps_global_cap(store):
    from types import SimpleNamespace

    from app.services.ai_runtime import _request, request_scope

    request = SimpleNamespace(client=SimpleNamespace(host="synthetic-eval"), headers={})
    with request_scope(store[0], request, quota_class="evaluation"):
        context = _request.get()
        assert context["minute_limit"] == 30 and context["day_limit"] == 200
    with request_scope(store[0], request):
        assert "minute_limit" not in _request.get()


def test_offline_fault_with_configured_model_still_never_sends_http(store, monkeypatch):
    from types import SimpleNamespace

    import httpx
    from app.evaluations.targets import execute
    from app.schemas.rag import GroundedDraft
    from app.services import llm, rag_generation
    from app.services.ai_prompts import GROUND
    from pydantic import SecretStr

    sent = []

    def forbidden(*args, **kwargs):
        sent.append(1)
        raise AssertionError("offline evaluation attempted network")

    monkeypatch.setattr(httpx.Client, "send", forbidden)
    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(metis_api_key=SecretStr("synthetic-test-only"), metis_model="gpt-6-luna"),
    )
    monkeypatch.setattr(rag_generation, "generate", lambda ctx: llm.structured(GroundedDraft, GROUND, ctx))
    case = next(c for c in load_suite().cases if c.id == "fault_provider_failure")
    checks, _ = execute(case, store[0])
    assert all(checks.values()) and not sent


def test_each_case_has_typed_explicit_rubric_and_no_unconsumed_expected_fields():
    from app.evaluations.schema import EvalCase

    cases = load_suite().cases
    for case in cases:
        assert case.rubric.method == "deterministic" and case.rubric.criteria
        changed = case.model_dump()
        changed["expected"]["silently_ignored_field"] = True
        with pytest.raises(ValueError):
            EvalCase.model_validate(changed)
        changed = case.model_dump()
        changed["rubric"]["criteria"].pop()
        with pytest.raises(ValueError):
            EvalCase.model_validate(changed)


def test_grader_rejects_missing_unknown_and_boolean_like_checks():
    from app.evaluations.grading import grade

    case = load_suite().cases[0]
    checks = {c.id: True for c in case.rubric.criteria}
    assert all(grade(case, checks, {})[0].values())
    for changed in [{}, {**checks, "arbitrary_success": True}, {**checks, "hard_exact": 1}]:
        assert not all(grade(case, changed, {})[0].values())


def test_primary_score_is_task_balanced_and_never_green_when_incomplete():
    cases = [c for c in load_suite().cases if c.task == "intent"][:2]
    cases += [next(c for c in load_suite().cases if c.task == "pipeline")]
    rows = [
        summary_row(
            c,
            status="pass" if c.task == "intent" else "fail",
            elapsed_ms=100,
            actual={"timing": {"target_ms": 90, "grading_ms": 10}},
            usage={},
        )
        for c in cases
    ]
    score = summarize(rows, cases, 1)
    assert score["quality_score"] == 50 and score["gate"] == "fail"
    assert score["target_p95_ms"] == 90
    assert summarize(rows[:-1], cases, 1)["quality_score"] is None


def test_frozen_sql_gold_is_independent_and_source_drift_blocks_execution(store):
    from app.evaluations.oracles import freeze
    from app.models.catalog import Shoe

    case = next(c for c in load_suite().cases if c.id == "retrieval_sql_0")
    reference = freeze(case, store[0])
    assert reference["expected_output"]["eligible_ids"]
    created = evaluations.create(store[0], RunInput())
    product = store[0].get(Shoe, reference["expected_output"]["eligible_ids"][0])
    product.name += " changed-source"
    store[0].commit()
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    assert run_next(factory)
    store[0].expire_all()
    result = evaluations.detail(store[0], created["id"])
    assert result["status"] == "interrupted" and result["summary"]["quality_score"] is None


def test_target_selection_and_requested_baseline_are_persisted(store):
    created = evaluations.create(store[0], RunInput(target="retrieval", profile="regression"))
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    assert run_next(factory)
    store[0].expire_all()
    detail = evaluations.detail(store[0], created["id"])
    assert all(c["task"] == "retrieval" for c in detail["suite_snapshot"])
    follow = evaluations.create(
        store[0], RunInput(target="retrieval", profile="regression", baseline_id=created["id"])
    )
    assert follow["provenance"]["baseline_id"] == created["id"]
    assert run_next(factory)
    store[0].expire_all()
    compared = evaluations.detail(store[0], follow["id"])["comparison"]
    assert compared["comparable"] and compared["metric_deltas"]["quality_score"] == 0


def test_pipeline_grader_does_not_trust_a_forged_validated_flag(store, monkeypatch):
    from copy import deepcopy

    from app.evaluations.oracles import freeze
    from app.evaluations.targets import execute
    from app.schemas.search import SearchIntent
    from app.services import rag_generation
    from app.services.rag_context import build, retrieve

    case = next(c for c in load_suite().cases if c.id == "pipeline_soft")
    case = case.model_copy(update={"reference": freeze(case, store[0])})
    ids = case.reference["expected_output"]["eligible_ids"][:9]
    response = dict(
        items=[{"product_id": sid} for sid in ids],
        status="ok",
        degraded_reason=None,
        eligible_count=len(ids),
        applied_hard_filters=case.expected["hard"],
        applied_preferences=case.expected["preferences"],
    )
    monkeypatch.setattr(
        "app.evaluations.targets.extract_turn",
        lambda *a: SearchIntent(
            hard_filters=case.expected["hard"],
            preferences=case.expected["preferences"],
            semantic_query="soft running shoes",
        ),
    )
    monkeypatch.setattr("app.evaluations.targets.recommendations.search", lambda *a, **kw: deepcopy(response))
    ctx = build(
        retrieve(store[0], ids),
        kind="recommendation",
        message=case.input["q"],
        requirements=dict(hard_filters=case.expected["hard"], preferences=case.expected["preferences"]),
        result=response,
    )
    forged = rag_generation.fallback(ctx)
    forged["claims"][0]["value"] = 999999
    forged.update(validation_status="validated", generation_source="llm", referenced_product_ids=ids)
    monkeypatch.setattr(rag_generation, "answer", lambda *a, **kw: deepcopy(forged))
    checks, actual = execute(case, store[0])
    assert not checks["grounded"] and not actual["answer_checks"]["values"]


def test_quota_wait_does_not_rebill_or_pollute_candidate_time(store, monkeypatch):
    from threading import Event

    from app.evaluations.runner import Policy
    from app.models.ai import AIBudget

    created = evaluations.create(store[0], RunInput())
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    with factory.begin() as session:
        claimed = repo.claim(session)
        owner = claimed.lease_owner
        session.add(
            AIBudget(key="peer-minute:synthetic:0", used=1, expires_at=repo.now() + timedelta(minutes=2))
        )
    clock = [59.0]
    monkeypatch.setattr("app.evaluations.runner.time", lambda: clock[0])
    monkeypatch.setattr("app.evaluations.runner.sleep", lambda n: clock.__setitem__(0, clock[0] + n))
    policy = Policy(factory, created["id"], 10, Event(), owner)
    policy.pace(dict(minute_limit=1, subject="synthetic", factory=factory), 1)
    assert clock[0] >= 60 and policy.admissions == 0
    with factory() as session:
        assert session.get(AIBudget, "peer-minute:synthetic:0").used == 1


def test_explicit_incompatible_baseline_is_rejected_before_any_model_run(store):
    baseline = evaluations.create(store[0], RunInput(target="retrieval", profile="regression"))
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    assert run_next(factory)
    store[0].expire_all()
    with pytest.raises(evaluations.EvalConflict, match="سازگار"):
        evaluations.create(store[0], RunInput(target="intent", baseline_id=baseline["id"]))


def test_numeric_field_metrics_use_same_equivalence_as_exact_grader():
    from app.evaluations.grading import field_metrics

    actual = {"hard_filters": {"weight_max": 250.0}, "preferences": {}}
    expected = {"hard": {"weight_max": 250}, "preferences": {}}
    metrics = field_metrics(actual, expected)
    assert metrics["f1"] == 1 and metrics["fp"] == metrics["fn"] == 0
    actual["hard_filters"]["weight_max"] = True
    assert field_metrics(actual, expected)["f1"] == 0


def test_cost_estimate_uses_verified_snapshot_and_never_invents_unknown_usage():
    from app.evaluations.costs import estimate, pricing_snapshot

    price = pricing_snapshot("gpt-6-luna")
    row = dict(model="gpt-6-luna", input_tokens=1000000, output_tokens=1000000)
    assert estimate([row], price)["amount"] == 1.045  # long-context tier
    row.update(input_tokens=10000, output_tokens=1000, cached_input_tokens=5000, cache_write_tokens=0)
    assert estimate([row], price)["amount"] == 0.001155
    row["output_tokens"] = None
    assert estimate([row], price)["amount"] is None
    assert estimate([], None)["amount"] == 0
    assert pricing_snapshot("unknown-model") is None


def test_explicit_case_selection_rejects_unknown_and_keeps_snapshot_scope(store):
    selected = "intent_shock_0"
    created = evaluations.create(
        store[0], RunInput(mode="live", profile="all", max_calls=1, case_ids=[selected])
    )
    detail = evaluations.detail(store[0], created["id"])
    assert [c["id"] for c in detail["suite_snapshot"]] == [selected]
    with pytest.raises(evaluations.EvalConflict):
        evaluations.create(store[0], RunInput(case_ids=["not-a-real-case"]))


def test_grading_bug_is_incomplete_instead_of_model_failure(store):
    from app.evaluations.runner import process

    created = evaluations.create(store[0], RunInput(case_ids=["guard_valid_0"]))
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    with factory.begin() as session:
        repo.claim(session)
    process(factory, created["id"], executor=lambda *a: ({"wrong_grader_key": True}, {}))
    store[0].expire_all()
    detail = evaluations.detail(store[0], created["id"])
    assert detail["summary"]["quality_score"] is None and detail["summary"]["gate"] == "incomplete"
    assert detail["results"][0]["reason"] == "inconsistent_evaluator_checks"


def test_grounding_does_not_require_optional_derived_comparison_but_checks_each_requested_fact(store):
    from app.evaluations.oracles import freeze

    case = next(c for c in load_suite().cases if c.id == "generation_weight")
    gold = freeze(case, store[0])["expected_output"]["required_evidence_ids"]
    assert "40586:weight_g" in gold and "40390:weight_g" in gold
    assert "compare:weight_g" not in gold


def test_only_declared_exact_preference_alternatives_are_accepted():
    from app.evaluations.grading import field_metrics, intent_checks
    from app.evaluations.schema import EvalCase

    case = next(c for c in load_suite().cases if c.id == "intent_flex_0")
    actual = dict(
        hard_filters=case.expected["hard"],
        preferences={"flexibility": "high", "usage": "gym"},
        unsupported_requirements=[],
        semantic_query="Flexible gym training shoes",
    )
    assert intent_checks(actual, case.expected)["preferences_exact"]
    assert field_metrics(actual, case.expected)["f1"] == 1
    actual["preferences"]["weight"] = "light"
    assert not intent_checks(actual, case.expected)["preferences_exact"]
    wrong = case.model_dump()
    wrong["expected"]["preference_alternatives"] = [{}]
    with pytest.raises(ValueError):
        EvalCase.model_validate(wrong)


def test_a_single_target_error_blocks_an_otherwise_high_quality_run():
    cases = select_cases(load_suite(), 'live', 'all')
    rows = [summary_row(c, trial=1, status='error' if c.id == 'intent_hiking_size' else 'pass',
                 elapsed_ms=1, actual={}, usage={}) for c in cases]
    result = summarize(rows, cases, 1)
    assert result['quality_score'] > 90
    assert result['gate'] == 'fail'
    assert 'intent_hiking_size' in result['target_errors']


def test_paraphrases_do_not_dilute_a_failing_semantic_family():
    from copy import deepcopy
    cases = [deepcopy(next(c for c in load_suite().cases if c.task == 'intent')) for _ in range(21)]
    for i, c in enumerate(cases):
        c.id = f'synthetic_case_{i}'
        c.family = 'many_easy_phrasings' if i < 20 else 'different_difficult_meaning'
        c.severity = 'quality'
    rows = [summary_row(c, trial=1, status='pass' if i < 20 else 'fail',
                 elapsed_ms=1, actual={}, usage={}) for i,c in enumerate(cases)]
    result = summarize(rows, cases, 1)
    assert result['quality_score'] == 50
    assert result['gate'] == 'fail'
    assert result['failing_families'] == ['intent/different_difficult_meaning']


def test_soft_brand_gold_rejects_mandatory_brand_and_dropped_meaning():
    from app.evaluations.grading import intent_checks
    case = next(c for c in load_suite().cases if c.id == 'v6_soft_brand_0')
    actual = dict(hard_filters={'category':['running-shoes']}, preferences={'weight':'light'},
                  semantic_query='Running shoes, preferably adidas', unsupported_requirements=[])
    assert all(intent_checks(actual, case.expected).values())
    assert not intent_checks({**actual,'hard_filters':{'category':['running-shoes'],'brand':['adidas']}}, case.expected)['hard_exact']
    assert not intent_checks({**actual,'semantic_query':'Running shoes'}, case.expected)['generation_preserved']
    assert not intent_checks({**actual,'preferences':{}}, case.expected)['preferences_exact']


def test_v6_has_language_controls_and_a_full_run_fits_the_explicit_budget():
    from collections import defaultdict
    suite = load_suite()
    assert suite.version == 'rad-shoe-eval-v6.10'
    live = select_cases(suite,'live','all')
    assert len(live) > 84 and sum(c.max_calls for c in live) <= 160
    assert {'inverse_weight','orthography','soft_brand','numeric_boundary','purchase_size','followup'} <= {
        tag for c in live for tag in c.tags}
    controls = defaultdict(set)
    for c in suite.cases:
        if 'contrast_control' in c.tags:
            controls[c.family].add(c.expected['accept'])
    assert controls and all(v == {False,True} for v in controls.values())
    assert all(c.split == 'regression' for c in suite.cases if c.family in {'intent_negative_brand','unsupported-budget_toman'})


def test_repeated_case_needs_all_trials_and_family_gate_is_not_rounded():
    from copy import deepcopy
    c = deepcopy(next(c for c in load_suite().cases if c.task=='intent'))
    c.severity = 'quality'
    rows = [summary_row(c, trial=i, status=status, elapsed_ms=1, actual={},usage={})
            for i,status in enumerate(['pass','fail','pass'],1)]
    result = summarize(rows,[c],3)
    assert result['quality_score'] == 0 and result['gate'] == 'fail'
    assert result['stability'][c.id] == {'passed':2,'trials':3}
    assert summarize(rows[:-1],[c],3)['quality_score'] is None


def test_v68_preserves_gold_and_versions_only_price_execution_policy():
    import json
    from pathlib import Path
    previous = json.loads((Path(__file__).parents[1] / 'app/content/evals/shoe-v6.7.json').read_text())
    from app.evaluations.schema import EvalSuite
    current = EvalSuite.model_validate_json((Path(__file__).parents[1] / 'app/content/evals/shoe-v6.8.json').read_text())
    assert len(current.cases) == len(previous['cases']) + 4
    for old, new in zip(previous['cases'], current.cases):
        assert new.id == old['id'] and new.split == old['split']
        assert new.expected == old['expected']
        if new.task == 'quality_hypothesis':
            assert new.max_calls == 0 and new.input['execution'] == 'deterministic'
        else:
            assert new.max_calls == old['max_calls'] and new.input == old['input']
