"""Independent outcomes for compound current intent and immutable result history."""

from copy import deepcopy
from types import SimpleNamespace

import pytest
from app.schemas.advisor_state import validated_state
from app.schemas.rag import FollowupDecision
from app.schemas.search import HardFilters, SearchIntent
from app.services import advisor_graph, advisor_shopping, rag_context, recommendations
from app.services.semantic_preferences import render, wishes

COMPOUND = "affordable minimalist walking shoes preferably Nike"
HARD = {
    "category": ["walking-shoes"],
    "weight_max": 250,
    "weight_max_exclusive": True,
    "drop_min": 4,
    "drop_min_exclusive": True,
    "drop_max": 10,
}


def conversation(query=COMPOUND, semantic=None):
    c = advisor_graph.initial_state(guided=True)
    c["intent"] = SearchIntent(
        hard_filters=HardFilters.model_validate(HARD), semantic_query=query, semantic_preferences=semantic
    ).model_dump()
    c["previous_requirements"] = SearchIntent(semantic_query="previous expensive retro shoes").model_dump()
    c["result_requirements"] = deepcopy(c["intent"])
    return validated_state(c)


def refine(c, *, query="", clear=(), message="ظاهر حجیم باشه به جای مینیمال", kind="refine", positions=()):
    c = deepcopy(c)
    c["followup"] = FollowupDecision(
        kind=kind,
        positions=list(positions),
        clear_semantic=list(clear),
        delta=SearchIntent(semantic_query=query),
    ).model_dump()
    return advisor_graph.refine_search(
        {"conversation": c, "request": {"message": message}}, {"configurable": {"session": None}}
    )["conversation"]


def effective(c):
    value = SearchIntent.model_validate(c["intent"])
    assert value.semantic_query == render(value.semantic_preferences)
    assert value.hard_filters.active() == HARD
    assert len(value.semantic_query) <= 1800
    assert len(value.semantic_preferences.context) <= 500
    return value.semantic_preferences


@pytest.mark.parametrize(
    "query",
    [
        COMPOUND,
        "preferably Nike affordable minimalist walking shoes",
        "walking shoes minimalist affordable preferably Nike",
        "walking shoes, preferably Nike, affordable and minimalist appearance",
    ],
)
def test_compound_replacement_preserves_independent_wishes(query):
    old = conversation(query)
    out = refine(old, query="chunky appearance")
    p = effective(out)
    assert p.brand == "Nike" and p.budget == "affordable" and p.appearance == "chunky appearance"
    assert "minimal" not in out["intent"]["semantic_query"]
    assert "minimal" not in p.context and not p.unresolved
    assert "walking shoes" in p.context
    assert out["previous_requirements"] == old["previous_requirements"]
    assert out["result_requirements"] == old["result_requirements"]


@pytest.mark.parametrize(
    "dimension,retained,removed",
    [
        ("brand", ["affordable", "minimalist"], "Nike"),
        ("budget", ["Nike", "minimalist"], "affordable"),
        ("appearance", ["Nike", "affordable"], "minimalist"),
    ],
)
def test_compound_removal_cannot_hide_or_resurrect(dimension, retained, removed):
    c = conversation()
    c["intent"]["evidence"] = {
        "semantic_preferences." + dimension: removed,
        "semantic_query": COMPOUND,
        "hard_filters.weight_max": "زیر 250 گرم",
    }
    out = refine(c, clear=[dimension], message="حذف ترجیح")
    for _ in range(12):
        out = refine(out, query="softer foam", message="نرم‌تر باشه")
    p = effective(out)
    assert getattr(p, dimension) is None
    assert removed not in out["intent"]["semantic_query"] and removed not in p.context
    assert all(value in out["intent"]["semantic_query"] for value in retained)
    assert "semantic_preferences." + dimension not in out["intent"]["evidence"]
    assert "semantic_query" not in out["intent"]["evidence"]
    assert out["intent"]["evidence"]["hard_filters.weight_max"] == "زیر 250 گرم"


@pytest.mark.parametrize(
    "delta",
    [
        "not minimalist anymore; chunky appearance",
        "chunky appearance instead of minimalist appearance",
        "مینیمال نباشه حجیم باشه",
    ],
)
def test_negated_old_appearance_never_becomes_active(delta):
    out = refine(conversation(), query=delta)
    p = effective(out)
    assert p.appearance in {"chunky appearance", "حجیم"}
    assert (
        "minimal" not in out["intent"]["semantic_query"] and "مینیمال" not in out["intent"]["semantic_query"]
    )
    assert p.budget == "affordable" and p.brand == "Nike"


@pytest.mark.parametrize(
    "text",
    [
        "کفش پیاده‌روی اقتصادی مینیمال ترجیحا نایکی",
        "ترجیحا نایکی اقتصادی مینیمال برای پیاده‌روی",
        "کفش پیاده‌روی، اقتصادی و مینیمال؛ ترجیحاً نایکی",
    ],
)
def test_persian_compound_wishes_without_punctuation_assumptions(text):
    out = refine(conversation(text), query="ظاهر حجیم")
    p = effective(out)
    assert p.brand == "نایکی" and p.budget == "اقتصادی" and p.appearance == "ظاهر حجیم"
    assert "مینیمال" not in out["intent"]["semantic_query"] and not p.unresolved


@pytest.mark.parametrize(
    "stored",
    [
        {"context": COMPOUND},
        {
            "brand": "preferably Nike",
            "budget": "affordable",
            "appearance": "minimalist appearance",
            "context": "walking shoes",
        },
        {
            "brand": "preferably Nike",
            "budget": "affordable",
            "appearance": "chunky appearance",
            "context": COMPOUND,
        },
    ],
)
def test_lazy_compatibility_removes_duplicates_and_ignores_stale_render(stored):
    out = refine(conversation("stale unrelated semantic query", stored), query="retro appearance")
    p = effective(out)
    assert p.brand == "Nike" and p.budget == "affordable" and p.appearance == "retro appearance"
    assert all(term not in p.context for term in ["minimal", "chunky", "affordable", "Nike"])
    assert "stale unrelated" not in out["intent"]["semantic_query"]


def test_soft_brand_removal_preserves_mandatory_brand_and_explicit_hard_removal_is_separate():
    from app.services import advisor_followup, requirement_changes

    c = conversation()
    c["intent"]["hard_filters"]["brand"] = ["Nike"]
    out = refine(c, clear=["brand"])
    assert out["intent"]["hard_filters"]["brand"] == ["Nike"]
    assert out["intent"]["semantic_preferences"]["brand"] is None
    decision = requirement_changes.removal_only("برند مهم نیست", c["intent"])
    new = advisor_followup.patch(SearchIntent.model_validate(c["intent"]), decision)
    assert not new.hard_filters.brand
    assert wishes(new).brand == "Nike"


def test_repeated_alternating_replacements_and_removals_are_bounded():
    c = conversation()
    for _ in range(24):
        c = refine(c, query="chunky appearance")
        c = refine(c, clear=["appearance"])
        c = refine(c, query="retro appearance")
        c = refine(c, query="softer foam")
    p = effective(c)
    assert p.appearance == "retro appearance" and p.budget == "affordable" and p.brand == "Nike"
    assert "minimal" not in c["intent"]["semantic_query"] and "chunky" not in c["intent"]["semantic_query"]
    assert p.context.count("softer foam") == 1 and not p.unresolved


def test_ambiguous_legacy_appearance_preserves_known_wishes_and_blocks_recommendation(monkeypatch):
    c = conversation("affordable walking shoes with an indescribable appearance preferably Nike")
    c = refine(c, query="softer foam")
    p = effective(c)
    assert p.brand == "Nike" and p.budget == "affordable"
    assert p.unresolved and "indescribable" in p.unresolved[0].text
    assert "indescribable" not in c["intent"]["semantic_query"]
    decided = advisor_graph.decide({"conversation": c})["conversation"]
    assert decided["phase"] == "clarifying" and decided["question"]["kind"] == "semantic_preferences"
    monkeypatch.setattr(
        recommendations, "search", lambda *a, **k: pytest.fail("ambiguous intent reached retrieval")
    )
    decided["phase"] = "review"
    with pytest.raises(advisor_graph.InvalidTurn):
        advisor_graph.recommend({"conversation": decided}, {"configurable": {"session": None}})
    resolved = refine(c, query="chunky appearance")
    assert not effective(resolved).unresolved
    assert effective(resolved).budget == "affordable"


def test_real_similar_reference_and_downstream_shopping_are_reconciled(monkeypatch):
    c = conversation()
    c["current_products"] = [{"product_id": 10, "name": "Fixture Shoe", "slug": "fixture-shoe"}]
    doc = SimpleNamespace(
        name="Fixture Shoe",
        facts={
            "measurements": {
                "weight_g": {"value": 240, "unit": "g", "provenance": {"origin": "lab_measured"}}
            }
        },
    )
    seen = {}

    def retrieve(session, ids, **kwargs):
        assert ids == [10]
        return {"docs": {10: doc}}

    monkeypatch.setattr(rag_context, "retrieve", retrieve)
    out = refine(
        c,
        query="lighter shoes with chunky appearance",
        kind="similar",
        positions=[1],
        message="مثل اولی، ولی سبک‌تر و با ظاهر حجیم",
    )
    assert out["similarity_anchor"] == 10
    assert out["intent"]["hard_filters"]["weight_max"] == 240
    assert out["intent"]["hard_filters"]["weight_max_exclusive"] is True
    out["phase"] = "review"
    monkeypatch.setattr("app.repositories.recommendations.reference_vector", lambda *a: [1.0] + [0.0] * 511)

    def search(session, request, encoder, **kwargs):
        seen["query"] = request.q
        seen["intent"] = kwargs["validated_intent"]
        assert encoder("ignored") == [1.0] + [0.0] * 511
        return {"items": [], "status": "ok"}

    def annotate(session, result, query):
        seen["shopping"] = query
        return result

    monkeypatch.setattr(recommendations, "search", search)
    monkeypatch.setattr(advisor_shopping, "annotate", annotate)
    result = advisor_graph.recommend({"conversation": out}, {"configurable": {"session": None}})[
        "conversation"
    ]
    for text in [seen["query"], seen["shopping"], seen["intent"].semantic_query]:
        assert all(w in text for w in ["Nike", "affordable", "chunky"]) and "minimal" not in text
    assert result["previous_requirements"] == c["result_requirements"]
    assert result["result_requirements"]["semantic_preferences"]["appearance"] == "chunky appearance"


def test_versioned_compound_gold_runs_production_paths_and_preserves_prior_cases(store):
    from pathlib import Path

    from app.evaluations.dataset import load_suite
    from app.evaluations.schema import EvalSuite
    from app.evaluations.targets import _execute

    root = Path(__file__).parents[1] / "app/content/evals"
    old = EvalSuite.model_validate_json((root / "shoe-v6.8.json").read_text())
    current = load_suite()
    assert [c.model_dump() for c in current.cases[: len(old.cases)]] == [c.model_dump() for c in old.cases]
    cases = [c for c in current.cases if c.id.startswith("compound_semantic_")]
    assert len(cases) == 13
    for case in cases:
        checks, actual = _execute(case, store[0])
        assert all(checks.values()), (case.id, checks, actual)
        assert case.split == "regression" and case.max_calls == 0
        assert set(checks) == {criterion.id for criterion in case.rubric.criteria}


@pytest.mark.parametrize(
    "corruption,criterion",
    [
        ("query", "semantic_absent"),
        ("context", "semantic_absent"),
        ("typed", "semantic_slots"),
        ("history", "history_preserved"),
        ("hard", "hard"),
    ],
)
def test_compound_judge_rejects_stale_text_and_state_corruption(store, monkeypatch, corruption, criterion):
    from app.evaluations.dataset import load_suite
    from app.evaluations.targets import _execute

    case = next(c for c in load_suite().cases if c.id == "compound_semantic_replace")
    original = advisor_graph.refine_search

    def corrupt(*args, **kwargs):
        output = original(*args, **kwargs)
        c = output["conversation"]
        if corruption == "query":
            c["intent"]["semantic_query"] += "; minimalist"
        elif corruption == "context":
            c["intent"]["semantic_preferences"]["context"] += "; minimalist"
        elif corruption == "typed":
            c["intent"]["semantic_preferences"]["appearance"] = "minimalist appearance"
        elif corruption == "history":
            c["previous_requirements"]["semantic_query"] = "changed historical meaning"
        else:
            c["intent"]["hard_filters"]["weight_max"] = 999
        return output

    monkeypatch.setattr(advisor_graph, "refine_search", corrupt)
    checks, _ = _execute(case, store[0])
    assert checks[criterion] is False and not all(checks.values())


def test_user_removal_wording_cannot_reenable_affordable_shopping(monkeypatch):
    c = refine(conversation(), clear=["budget"], message="ارزان بودن مهم نیست")
    c["current_user_message"] = "ارزان بودن مهم نیست"
    c["phase"] = "review"
    seen = {}

    def search(*args, **kwargs):
        return {"items": [], "status": "ok"}

    def shopping(session, result, text):
        seen["text"] = text
        return result

    advisor_graph.recommend(
        {"conversation": c},
        {"configurable": {"session": None, "recommendation_search": search, "shopping_annotator": shopping}},
    )
    assert seen["text"] == c["intent"]["semantic_query"]
    assert "affordable" not in seen["text"] and "ارزان" not in seen["text"]


def test_negation_removes_only_the_named_appearance():
    c = refine(conversation(), query="not chunky anymore")
    assert effective(c).appearance == "minimalist"
    c = refine(c, query="not minimalist anymore")
    assert effective(c).appearance is None
    assert "minimal" not in c["intent"]["semantic_query"]
    assert effective(c).brand == "Nike" and effective(c).budget == "affordable"


def test_unresolved_choice_requires_explicit_consent_and_preserves_known_residual():
    c = conversation("affordable waterproof walking shoes with indescribable appearance preferably Nike")
    c = refine(c, query="softer foam")
    c = advisor_graph.decide({"conversation": c})["conversation"]
    assert c["phase"] == "clarifying"
    request = {"action": "choice", "choice": "omit_semantic_unresolved"}
    state = advisor_graph.interpret({"conversation": c, "request": request}, {"configurable": {"brands": []}})
    merged = advisor_graph.merge(state)["conversation"]
    p = effective(merged)
    assert not p.unresolved and p.brand == "Nike" and p.budget == "affordable"
    assert "waterproof walking shoes" in p.context
