"""Regressions from the architecture audit; no real model requests."""

from copy import deepcopy

import pytest
from app.schemas.rag import FollowupDecision
from app.schemas.search import HardFilters, Preferences, SearchIntent, SearchRequest
from app.services import advisor_followup, advisor_graph, rag_generation, search
from app.services.rag_context import build, retrieve
from app.services.search_intent import validate_intent


def test_h1_resolving_weight_conflict_preserves_stricter_drop():
    old = SearchIntent(
        hard_filters=HardFilters.model_validate(
            {"category": ["running-shoes"], "weight_max": 250, "drop_max": 5}
        ),
        preferences=Preferences(weight="light"),
        semantic_query="running shoes",
    )
    incoming = SearchIntent(
        hard_filters=HardFilters.model_validate({"weight_min": 300, "drop_max": 8}),
        semantic_query="running shoes",
    )
    state = advisor_graph.initial_state()
    state["intent"] = old.model_dump()
    state = advisor_graph.merge(dict(conversation=state, incoming=incoming.model_dump(), selection=""))[
        "conversation"
    ]
    advisor_graph.decide({"conversation": state})
    state = advisor_graph.run(state, dict(action="choice", choice="use_incoming"), None, [])
    assert state["intent"]["hard_filters"]["weight_min"] == 300
    assert state["intent"]["hard_filters"]["drop_max"] == 5


@pytest.mark.parametrize(
    "message,payload",
    [
        (
            "کفش زیر 250 گرم",
            dict(
                hard_filters={"weight_min": 250},
                semantic_query="heavy shoes",
                evidence={"hard_filters.weight_min": "زیر 250 گرم"},
            ),
        ),
        (
            "برای دویدن فوم نرم میخوام",
            dict(
                preferences={"cushion": "firm"},
                semantic_query="firm shoes",
                evidence={"preferences.cushion": "فوم نرم"},
            ),
        ),
        (
            "برای کوه کفش میخوام",
            dict(
                hard_filters={"category": ["running-shoes"]},
                semantic_query="running shoes",
                evidence={"hard_filters.category": "برای کوه"},
            ),
        ),
        ("برای دویدن کفشی که درد زانو را حتما درمان کند", dict(semantic_query="running shoes")),
        (
            "برای دویدن نمیخوام، برای پیاده روی میخوام",
            dict(
                hard_filters={"category": ["running-shoes"]},
                semantic_query="running shoes",
                evidence={"hard_filters.category": "برای دویدن"},
            ),
        ),
        (
            "Nike نمیخوام",
            dict(
                hard_filters={"brand": ["Nike"]},
                semantic_query="Nike shoes",
                evidence={"hard_filters.brand": "Nike"},
            ),
        ),
    ],
)
def test_h2_semantically_incompatible_model_intent_is_rejected(message, payload):
    with pytest.raises(ValueError):
        validate_intent(payload, message, ["Nike"])


def test_h3_stale_score_explanation_cannot_become_current_fact(store):
    data = retrieve(store[0], [40586])
    result = {
        "items": [
            dict(product_id=40586, match_score=99, search_explanation="وزن: 999 g", evidence_hash="stale")
        ]
    }
    context = build(
        data,
        kind="answer",
        message="چرا این مدل؟",
        requirements={},
        result=result,
        attributes=["score", "weight"],
    )
    assert "999" not in str(context)
    assert context["required_fact_ids"]


def test_h4_previous_score_uses_previous_result_not_current(monkeypatch):
    state = advisor_graph.initial_state()
    old = dict(items=[dict(product_id=10, name="A", slug="a", match_score=20)])
    current = dict(items=[dict(product_id=10, name="A", slug="a", match_score=99)])
    state.update(
        phase="results",
        current_products=[dict(product_id=10, name="A", slug="a")],
        previous_products=[dict(product_id=10, name="A", slug="a")],
        result=current,
        previous_result=old,
        previous_requirements=SearchIntent(preferences=Preferences(width="wide")).model_dump(),
        followup=FollowupDecision(
            kind="answer", scope="previous", positions=[1], attributes=["score"]
        ).model_dump(),
    )
    captured = {}

    def answer(session, **kw):
        captured.update(kw)
        return {"answer": "audit mock"}

    monkeypatch.setattr(rag_generation, "answer", answer)
    advisor_graph.respond(
        dict(conversation=deepcopy(state), request=dict(action="message", message="گزینه اول قبلی")),
        {"configurable": {"session": None}},
    )
    assert captured["result"]["items"][0]["match_score"] == 20


def test_explicit_ordinals_override_incorrect_model_positions(monkeypatch):
    state = advisor_graph.initial_state()
    state["current_products"] = [dict(product_id=i, name=f"Shoe {i}", slug=f"shoe-{i}") for i in [10, 20, 30]]
    monkeypatch.setattr(
        advisor_followup,
        "structured",
        lambda *a: FollowupDecision(kind="compare", positions=[2, 3], attributes=["weight"]),
    )
    decision = advisor_followup.route("کفش اول و سوم را مقایسه کن", state, [])
    assert advisor_followup.targets(state, decision) == [10, 30]


@pytest.mark.parametrize("stage", ["retrieve", "build"])
def test_rag_context_failure_keeps_valid_search_results(store, monkeypatch, stage):
    monkeypatch.setattr(
        "app.services.recommendations.extract_intent",
        lambda *a: SearchIntent(
            hard_filters=HardFilters.model_validate({"category": ["running-shoes"]}),
            semantic_query="running shoes",
        ).model_dump(),
    )
    monkeypatch.setattr(search, "query_vector", lambda _: [1.0] + [0.0] * 511)

    def fail(*a, **kw):
        raise RuntimeError("mocked evidence failure")

    monkeypatch.setattr(rag_generation, stage, fail)
    result = search.search(store[0], SearchRequest(q="برای دویدن"))
    assert result["items"] and result["status"] == "ok"
    assert result["grounded_response"]["generation_source"] == "deterministic"


def test_state_validation_rejects_cross_snapshot_reference_order():
    from app.schemas.advisor_state import validated_state

    state = advisor_graph.initial_state()
    state.update(
        result={"items": [dict(product_id=1, name="A", slug="a")]},
        current_products=[dict(product_id=2, name="B", slug="b")],
    )
    with pytest.raises(ValueError):
        validated_state(state)


def test_explicit_negative_preference_is_not_positive():
    with pytest.raises(ValueError):
        validate_intent(
            dict(
                semantic_query="soft shoes",
                preferences={"cushion": "soft"},
                evidence={"preferences.cushion": "نرم"},
            ),
            "کفش نرم نمیخوام",
            [],
        )


def test_short_clarification_preserves_foam_topic(monkeypatch):
    state = advisor_graph.initial_state()
    state.update(
        current_products=[dict(product_id=10, name="A", slug="a")],
        pending_followup=dict(kind="answer", scope="current", attributes=["foam"]),
    )
    monkeypatch.setattr(
        advisor_followup,
        "structured",
        lambda *a: FollowupDecision(kind="answer", positions=[1], attributes=["weight"]),
    )
    decision = advisor_followup.route("اولی", state, [])
    assert decision.attributes == ["foam"] and decision.positions == [1]


def test_corrected_soft_preference_does_not_keep_old_semantic_value():
    old = SearchIntent(preferences=Preferences(cushion="soft"), semantic_query="soft foam shoes")
    new = SearchIntent(preferences=Preferences(cushion="firm"), semantic_query="firm foam shoes")
    merged, _ = advisor_graph.combine(old, new)
    assert merged.preferences.cushion == "firm" and "soft" not in merged.semantic_query


def test_evidence_sql_failure_does_not_abort_confirmed_session(client, monkeypatch):
    from uuid import uuid4

    from sqlalchemy import text

    monkeypatch.setattr(
        advisor_graph,
        "extract_turn",
        lambda *a: SearchIntent(
            hard_filters=HardFilters.model_validate({"category": ["running-shoes"], "weight_max": 250}),
            semantic_query="running shoes",
        ),
    )
    monkeypatch.setattr(search, "query_vector", lambda _: [1.0] + [0.0] * 511)
    def failed_sql(session, *a, **kw):
        session.execute(text("SELECT audit_intentionally_missing_column FROM shoes"))

    monkeypatch.setattr(rag_generation, "retrieve", failed_sql)

    state = client.get("/api/advisor/session").json()
    state = client.post(
        "/api/advisor/turn",
        json=dict(request_id=str(uuid4()), version=state["version"], message="برای دویدن"),
    ).json()

    response = client.post(
        "/api/advisor/turn", json=dict(request_id=str(uuid4()), version=state["version"], action="confirm")
    )
    assert response.status_code == 200
    state = response.json()
    assert state["result"]["items"] and state["rag_response"]["validation_status"] == "unavailable"
    assert client.get("/api/advisor/session").json()["version"] == state["version"]


@pytest.mark.parametrize(
    "message",
    [
        "کفش با ارتفاع پنجه حداکثر 15 میلی متر میخوام",
        "Forefoot stack height at most 15 mm",
        "کفش با عرض حداقل 10 سانتی متر میخوام",
    ],
)
def test_unsupported_length_is_preserved_and_never_misread_as_drop(message):
    result = validate_intent(dict(semantic_query=message), message, [])
    assert result.hard_filters.drop_max is None and result.hard_filters.drop_min is None
    assert result.unsupported_requirements


def test_drop_and_unsupported_height_are_validated_independently():
    message = "دراپ حداکثر 6 میلی متر و ارتفاع پنجه حداکثر 15 میلی متر میخوام"
    result = validate_intent(
        dict(
            semantic_query=message,
            hard_filters={"drop_max": 6},
            evidence={"hard_filters.drop_max": "دراپ حداکثر 6 میلی متر"},
        ),
        message,
        [],
    )
    assert result.hard_filters.drop_max == 6 and result.unsupported_requirements
    with pytest.raises(ValueError):
        validate_intent(dict(semantic_query=message), message, [])
    with pytest.raises(ValueError):
        validate_intent(
            dict(
                semantic_query=message,
                hard_filters={"drop_max": 15},
                evidence={"hard_filters.drop_max": "ارتفاع پنجه حداکثر 15 میلی متر"},
            ),
            message,
            [],
        )


@pytest.mark.parametrize(
    "message,label",
    [
        ("کفش با جذب ضربه بالا میخوام", "High shock absorption"),
        ("Shoes with high shock absorption", "High shock absorption"),
    ],
)
def test_explicit_absorption_is_supported_without_inventing_foam_softness(message, label):
    result = validate_intent(dict(semantic_query=message, unsupported_requirements=[label]), message, [])
    assert result.preferences.cushioning == "high" and result.preferences.cushion is None
    assert not result.unsupported_requirements


def test_absorption_recovery_does_not_remove_medical_or_negative_needs():
    message = "جذب ضربه بالا که باید درد را درمان کند"
    result = validate_intent(
        dict(
            semantic_query=message,
            unsupported_requirements=["High shock absorption", "باید درد را درمان کند"],
        ),
        message,
        [],
    )
    assert (
        result.preferences.cushioning == "high" and "باید درد را درمان کند" in result.unsupported_requirements
    )
    negative = "جذب ضربه بالا نمیخوام"
    result = validate_intent(dict(semantic_query=negative), negative, [])
    assert result.preferences.cushioning is None


def test_english_inverse_weight_and_negative_drop_are_not_reversed():
    for query, hard in [
        ("Shoes must not weigh more than 250 grams", {"weight_max": 250}),
        ("Shoes must not weigh less than 200 grams", {"weight_min": 200}),
        ("کفش با دراپ حداقل -1 میلی متر میخوام", {"drop_min": -1}),
    ]:
        field = next(iter(hard))
        parsed = validate_intent(
            dict(semantic_query=query, hard_filters=hard, evidence={"hard_filters." + field: query}),
            query,
            [],
        )
        assert parsed.hard_filters.active() == hard
        with pytest.raises(ValueError):
            validate_intent(dict(semantic_query=query), query, [])


def test_unambiguous_gym_activity_cannot_disappear_but_negation_is_preserved():
    for q in ["برای باشگاه کفش با انعطاف بالا میخوام", "Flexible shoes for gym training"]:
        parsed = validate_intent(dict(semantic_query=q), q, [])
        assert parsed.hard_filters.category == ["training-shoes"]
    q = "برای باشگاه نمیخوام"
    assert not validate_intent(dict(semantic_query=q), q, []).hard_filters.category


def test_reference_attributes_need_explicit_question_or_pending_topic():
    from app.evaluations.targets import conversation
    from app.services.advisor_references import resolve

    for q in ["کدوم بهتره؟", "کفش نهم رو مقایسه کن", "کفش اول و دوم سری قبلی رو مقایسه کن"]:
        decision = resolve(q, conversation(), FollowupDecision(kind="compare", attributes=["weight"]))
        assert decision.attributes == []
    decision = resolve(
        "وزن اولی چقدره؟", conversation(), FollowupDecision(kind="answer", attributes=["foam"])
    )
    assert decision.attributes == ["weight"]


def test_pure_brand_removal_is_deterministic_and_preserves_other_constraints(monkeypatch):
    from app.evaluations.targets import conversation

    monkeypatch.setattr(
        advisor_followup, "structured", lambda *a: pytest.fail("removal-only command charged the model")
    )
    decision = advisor_followup.route("برند دیگر مهم نیست؛ محدودیت برند را حذف کن", conversation(), ["Nike"])
    patched = advisor_followup.patch(SearchIntent.model_validate(conversation()["intent"]), decision)
    assert decision.clear_hard == ["brand"] and patched.hard_filters.weight_max == 250
    assert not patched.hard_filters.brand
