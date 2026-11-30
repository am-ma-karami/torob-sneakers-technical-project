"""Judge tests use valid controls and corrupt outputs, independent of model luck."""

from copy import deepcopy

import pytest
from app.evaluations.dataset import load_suite
from app.evaluations.grading import equal_fields, grounded_checks
from app.evaluations.oracles import freeze
from app.evaluations.targets import rag_context
from app.services import rag_generation


def test_exact_fields_distinguish_booleans_from_numeric_bounds():
    assert equal_fields({"weight_max": 1.0}, {"weight_max": 1})
    assert not equal_fields({"weight_max": True}, {"weight_max": 1})
    assert not equal_fields({"weight_max": False}, {})
    assert equal_fields({"drop_min": 0, "drop_min_exclusive": False}, {"drop_min": 0.0})


def test_grounding_judge_rejects_invented_followups(store):
    context = rag_context(store[0], ["weight"])
    correct = rag_generation.fallback(context)
    assert all(grounded_checks(context, correct).values())
    wrong = deepcopy(correct)
    wrong["suggested_followups"] = ["این کفش درمان زانو را تضمین می‌کند"]
    assert not all(grounded_checks(context, wrong).values())


@pytest.mark.parametrize("corruption", [
    "number", "numeric_string", "boolean", "unit", "identity", "field", "evidence",
    "wording", "duplicate", "empty", "response_type", "public_text", "public_cards",
    "public_references", "followup",
])
def test_grounding_judge_accepts_control_and_rejects_corrupt_output(store, corruption):
    context = rag_context(store[0], ["weight"], kind="recommendation")
    correct = rag_generation.public(context, rag_generation.fallback(context), "llm")
    assert all(grounded_checks(context, correct).values())
    wrong = deepcopy(correct)
    claim = wrong["claims"][0]
    if corruption in {"number", "numeric_string", "boolean"}:
        claim["value"] = {"number": 999999, "numeric_string": str(claim["value"]), "boolean": True}[corruption]
    elif corruption == "unit":
        claim["unit"] = "kg"
    elif corruption == "identity":
        claim["product_ids"] = [999999]
    elif corruption == "field":
        claim["field"] = "invented_weight"
    elif corruption == "evidence":
        claim["evidence_id"] = "fabricated"
    elif corruption == "wording":
        claim["text"] = "این کفش موجودی سایز 42 دارد"
    elif corruption == "duplicate":
        wrong["claims"].append(deepcopy(claim))
    elif corruption == "empty":
        wrong["claims"] = []
    elif corruption == "response_type":
        wrong["response_type"] = "compare"
    elif corruption == "public_text":
        wrong["answer"] += "\nموجودی سایز 42 تأیید شد."
    elif corruption == "public_cards":
        wrong["products"][0]["product_id"] = 999999
    elif corruption == "public_references":
        wrong["referenced_product_ids"].append(999999)
    else:
        wrong["suggested_followups"] = ["درمان قطعی زانو را تأیید کن"]
    assert not all(grounded_checks(context, wrong).values()), corruption


def test_production_cases_run_actual_path_and_fail_when_facts_are_dropped(store, monkeypatch):
    from app.evaluations.targets import execute

    case = next(c for c in load_suite().cases if c.id == "production_many_facts")
    checks, actual = execute(case, store[0])
    assert all(checks.values())
    incomplete = deepcopy(actual["draft"])
    incomplete["claims"] = incomplete["claims"][:2]
    incomplete["answer"] = "\n".join(c["text"] for c in incomplete["claims"])
    monkeypatch.setattr(rag_generation, "answer", lambda *a, **kw: incomplete)
    checks, _ = execute(case, store[0])
    assert not checks["requested_coverage"]


@pytest.mark.parametrize("identifier", ["intent_wide_0", "intent_wide_1"])
def test_walking_oracle_accepts_redundant_activity_but_not_unrelated_preferences(identifier):
    from app.evaluations.grading import field_metrics, intent_checks

    case = next(c for c in load_suite().cases if c.id == identifier)
    actual = dict(
        hard_filters=case.expected["hard"], preferences={"width": "wide", "usage": "walking"},
        unsupported_requirements=[], semantic_query="Walking shoes with a roomy toe box",
    )
    assert intent_checks(actual, case.expected)["preferences_exact"]
    assert field_metrics(actual, case.expected)["f1"] == 1
    actual["preferences"]["usage"] = "hiking"
    assert not intent_checks(actual, case.expected)["preferences_exact"]
    actual["preferences"] = {"width": "wide", "usage": "walking", "weight": "light"}
    assert not intent_checks(actual, case.expected)["preferences_exact"]


def test_distance_oracle_understands_unit_abbreviations_without_accepting_other_needs():
    import re

    case = next(c for c in load_suite().cases if c.id == "intent_unsupported_distance_guarantee")
    pattern = case.expected["unsupported_pattern"]
    for text in ["Must be suitable for running 42 km.", "suitable for 42 kilometres", "مسافت 42 کیلومتر"]:
        assert re.search(pattern, text, re.I)
    for text in ["Exact stock availability", "Nike exclusion", "medical guarantee"]:
        assert not re.search(pattern, text, re.I)


def test_large_deterministic_context_preserves_requested_facts(store):
    import json

    from app.services.rag_context import build, retrieve

    original = retrieve(store[0], [40586])
    # Synthetic boundary fixture: 9 products, legal-length names, 6 attributes.
    ids = list(range(100001, 100010))
    products = {sid: dict(original["products"][40586], name="Synthetic product " + "A" * 200) for sid in ids}
    data = dict(products=products, docs={sid: original["docs"][40586] for sid in ids}, allowed=ids)
    attrs = ["weight", "drop", "stack", "width", "foam", "breathability"]
    context = build(data, kind="compare", message="compare all recorded measurements", requirements={}, attributes=attrs)
    for sid in ids:
        assert f"{sid}:weight_g" in context["facts"]
        assert f"{sid}:drop_mm" in context["facts"]
    assert len([f for f in context["facts"].values() if len(f["product_ids"]) == 1]) >= 9 * 6
    assert len(json.dumps(context, ensure_ascii=False)) > 30000


def test_reference_cannot_silently_omit_a_requested_sql_fact(store, monkeypatch):
    case = next(c for c in load_suite().cases if c.id == "generation_weight")
    context = rag_context(store[0], ["weight"], identifiers=case.expected["product_ids"])
    context["facts"].pop("40586:weight_g")
    monkeypatch.setattr("app.evaluations.targets.rag_context", lambda *a, **kw: context)
    assert freeze(case, store[0]).get("invalid") == "reference_preparation_failed"


def test_real_deterministic_answer_covers_all_requested_measurements(store, monkeypatch):
    def forbidden(*args):
        raise AssertionError("Numeric production answers must not call the provider")

    monkeypatch.setattr(rag_generation, "generate", forbidden)
    ids = [40586, 40390, 32423]
    attrs = ["weight", "drop", "stack"]
    context = rag_context(store[0], attrs, kind="compare", identifiers=ids)
    expected = {key for key, fact in context["facts"].items() if len(fact["product_ids"]) == 1}
    assert len(expected) > 8
    result = rag_generation.answer(
        store[0], identifiers=ids, kind="compare", message="وزن، دراپ و ارتفاع‌ها را مقایسه کن",
        requirements={}, attributes=attrs,
    )
    assert result["generation_source"] == "deterministic"
    assert expected <= {claim["evidence_id"] for claim in result["claims"]}
