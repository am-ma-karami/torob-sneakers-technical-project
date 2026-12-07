"""User-authored shopping examples and bounded, no-provider graph tests."""

from copy import deepcopy

import pytest
from app.schemas.search import SearchIntent
from app.services.search_intent import validate_intent

QUERY = "برای پیاده‌روی کفش می‌خوام. ترجیحا نایکی باشه و ارزان باشه ولی عمرش زیاد باشه و زود خراب نشه"


def test_native_plan_cannot_silently_omit_explicit_walking_eligibility():
    actual = validate_intent(dict(preferences={"usage": "walking", "durability": "high"},
        semantic_query="Walking shoes, preferably Nike, affordable and durable",
        evidence={"preferences.usage": "برای پیاده‌روی", "preferences.durability": "عمرش زیاد باشه"}), QUERY, ["Nike"])
    assert actual.hard_filters.category == ["walking-shoes"]
    assert actual.hard_filters.brand == []


@pytest.mark.parametrize("message", ["برای پیاده‌روی نمی‌خوام", "نه برای پیاده‌روی", "ترجیحا برای پیاده‌روی", "برای دویدن و پیاده‌روی"])
def test_literal_activity_recovery_never_promotes_negative_soft_or_mixed_use(message):
    actual = validate_intent(dict(semantic_query="shoes"), message, [])
    assert actual.hard_filters.category == []


def test_walking_preferred_nike_affordable_and_long_life_are_supported():
    intent = validate_intent(
        dict(
            hard_filters={"category": ["walking-shoes"], "brand": ["Nike"]},
            preferences={"durability": "high"},
            semantic_query="walking shoes, preferably Nike, affordable and durable",
            unsupported_requirements=["Affordable"],
            evidence={
                "hard_filters.category": "برای پیاده‌روی",
                "hard_filters.brand": "ترجیحا نایکی باشه",
                "preferences.durability": "عمرش زیاد باشه",
            },
        ),
        QUERY,
        ["Nike"],
    )
    assert intent.hard_filters.brand == []
    assert intent.preferences.durability == "high"
    assert not intent.unsupported_requirements


@pytest.mark.parametrize("clause", ["Price must be under 100 dollars", "Cheap and cure foot pain"])
def test_affordability_never_discards_numeric_or_medical_clauses(clause):
    actual = validate_intent(
        dict(semantic_query="affordable shoes", unsupported_requirements=[clause]), "کفش ارزان میخوام", []
    )
    assert actual.unsupported_requirements == [clause]


def test_guided_session_returns_candidates_without_a_fake_confirmation(monkeypatch):
    from app.services import advisor_graph, rag_generation, recommendations

    monkeypatch.setattr("app.services.advisor_shopping.annotate", lambda session, result, text: result)

    monkeypatch.setattr(
        advisor_graph,
        "extract_turn",
        lambda *a: SearchIntent(
            hard_filters={"category": ["walking-shoes"]},
            preferences={"durability": "high"},
            semantic_query="durable walking shoes",
        ),
    )
    card = dict(product_id=1, name="Synthetic walking shoe", slug="synthetic-walking-shoe")
    monkeypatch.setattr(
        recommendations, "search", lambda *a, **kw: dict(items=[deepcopy(card)], returned=1, status="ok")
    )
    monkeypatch.setattr(
        rag_generation,
        "answer",
        lambda *a, **kw: dict(answer="یک گزینهٔ نزدیک با شواهد موجود.", referenced_product_ids=[1]),
    )
    c = advisor_graph.run(
        advisor_graph.initial_state(guided=True), dict(action="message", message=QUERY), None, ["Nike"]
    )
    assert c["phase"] == "results" and len(c["current_products"]) == 1
    assert c["clarification_count"] == 0
    assert [m["role"] for m in c["messages"]].count("user") == 1


def test_guided_questions_stop_at_three_without_erasing_unverified_needs():
    from app.services.advisor_graph import decide, initial_state

    c = initial_state(guided=True)
    c["intent"] = SearchIntent(
        semantic_query="shoes", unsupported_requirements=["Must cure foot pain"]
    ).model_dump()
    for _ in range(5):
        c = decide(dict(conversation=c))["conversation"]
    assert c["clarification_count"] == 3
    assert c["question"] is None
    assert c["intent"]["unsupported_requirements"] == ["Must cure foot pain"]


def test_failed_model_interpretation_can_recover_only_literal_supported_needs(monkeypatch):
    from app.services import advisor_graph
    from app.services.search_intent import IntentNeedsClarification

    def reject(*a):
        raise IntentNeedsClarification("synthetic_validation_rejection")

    monkeypatch.setattr(advisor_graph, "extract_turn", reject)
    s = advisor_graph.interpret(
        dict(
            conversation=advisor_graph.initial_state(guided=True),
            request=dict(action="message", message=QUERY),
        ),
        dict(configurable=dict(brands=["Nike"])),
    )
    assert s["incoming"]["hard_filters"]["category"] == ["walking-shoes"]
    assert s["incoming"]["hard_filters"]["brand"] == []
    assert s["incoming"]["preferences"]["durability"] == "high"


def test_new_admin_eval_cases_execute_the_real_guidance_and_price_judges_without_provider(monkeypatch):
    from app.evaluations.dataset import load_suite
    from app.evaluations.targets import _execute

    monkeypatch.setattr("app.evaluations.targets.repository.known_brands", lambda *a: ["Nike", "adidas"])
    cases = [
        c
        for c in load_suite().cases
        if c.task in {"guidance", "price_context"} or c.id in {"shopping_normalized_walking", "shopping_omitted_walking_category"}
    ]
    assert len(cases) == 9
    for case in cases:
        checks, _ = _execute(case, None)
        assert all(checks.values()), (case.id, checks)


def test_question_budget_does_not_prevent_broad_candidates_when_activity_is_unknown():
    from app.services.advisor_graph import decide, initial_state

    c = initial_state(guided=True)
    c["clarification_count"] = 3
    c["intent"] = SearchIntent(semantic_query="shoes").model_dump()
    c = decide(dict(conversation=c))["conversation"]
    assert c["phase"] == "review" and c["question"] is None
    assert c["intent"]["hard_filters"]["category"] == []


def test_native_tool_uses_compatible_metis_options_without_changing_other_purposes():
    from app.core.config import Settings
    from app.services.llm import effective_options

    settings = Settings(_env_file=None, metis_model="gpt-6-luna")
    assert effective_options(settings)["reasoning_effort"] == "low"
    assert effective_options(settings, tool_calling=True)["reasoning_effort"] == "none"
    assert effective_options(settings, tool_calling=True)["max_completion_tokens"] == 4000


def test_catalog_tool_scope_is_request_local_and_does_not_leak():
    from app.services.advisor_tools import catalog_tool_enabled, catalog_tool_scope

    assert not catalog_tool_enabled.get()
    with catalog_tool_scope():
        assert catalog_tool_enabled.get()
        with catalog_tool_scope(False):
            assert not catalog_tool_enabled.get()
        assert catalog_tool_enabled.get()
    assert not catalog_tool_enabled.get()
