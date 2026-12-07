"""Manually specified regressions for memory, model coverage and Iranian evidence."""
from copy import deepcopy

import pytest
from app.schemas.rag import FollowupDecision
from app.schemas.search import HardFilters, Preferences, SearchIntent, SearchRequest
from app.services import advisor_graph, recommendations
from app.services.advisor_references import resolve


def test_pending_memory_does_not_override_an_explicit_new_topic():
    conversation = dict(current_products=[dict(product_id=40586, name="adidas Adizero EVO SL")],
                        pending_followup=dict(kind="answer", scope="current", attributes=["foam"]))
    actual = resolve("تنفس پذیری گزینه اول چطوره؟", conversation, FollowupDecision(kind="answer"))
    assert actual.attributes == ["breathability"]


def test_previous_result_with_unknown_requirement_memory_does_not_crash(store, monkeypatch):
    conversation = advisor_graph.initial_state()
    conversation.update(phase="results", previous_products=[dict(product_id=40586, name="adidas Adizero EVO SL")],
                        previous_requirements=None,
                        followup=FollowupDecision(kind="answer", scope="previous", positions=[1], attributes=["weight"]).model_dump())
    monkeypatch.setattr("app.services.rag_generation.answer", lambda session, **kw: dict(answer="مقدار مستند", requirements=kw["requirements"]))
    result = advisor_graph.respond(dict(conversation=deepcopy(conversation), request=dict(action="message", message="وزن اولی قبلی چقدر بود؟")),
        dict(configurable=dict(session=store[0])))
    assert result["conversation"]["intent"] == conversation["intent"]
    assert result["conversation"]["rag_response"]["requirements"]["snapshot_requirements_verified"] is False


def test_partial_e5_coverage_keeps_clip_text_fallback_per_product(store, monkeypatch):
    intent = SearchIntent(semantic_query="lightweight running shoes", preferences=Preferences(weight="light"))
    monkeypatch.setattr(recommendations.repository, "has_multilingual_text", lambda *a: True)
    monkeypatch.setattr("app.services.search.text_query_vector", lambda *a: [1.] + [0.] * 383)
    monkeypatch.setattr(recommendations.repository, "multilingual_scores", lambda *a: {40586: .9})
    monkeypatch.setattr(recommendations.repository, "semantic_scores", lambda *a: {
        40586: dict(text=.2, image=.8), 40390: dict(text=.7, image=.9)})
    calls = []
    actual = recommendations.search(store[0], SearchRequest(q="کفش سبک", hard_filters=HardFilters()),
        lambda q: calls.append(q) or [1.] + [0.] * 511, validated_intent=intent)
    rows = {r["product_id"]: r for r in actual["items"]}
    assert rows[40586]["semantic_scores"]["text"] == .9
    assert rows[40390]["semantic_scores"]["text"] == .7
    assert len(calls) == 1
    assert actual["retrieval_focus"] == "technical"
    assert actual["model_policy"]["clip_text_fallback_products"] == 1
    assert actual["model_policy"]["e5_text_products"] == 1
    assert actual["model_policy"]["image_influences_ranking"] is False
    doc = recommendations.repository.evidence(store[0], recommendations.repository.eligible(store[0], HardFilters(), identifiers=[40390]))[40390]
    from app.services.recommendation_scoring import score_product
    baseline = score_product(doc, intent.preferences, {}, 0, True, focus='technical')
    repaired = score_product(doc, intent.preferences, {'text': .7}, 0, True, focus='technical')
    assert repaired['ranking_score'] - baseline['ranking_score'] == pytest.approx(10.5)
    assert repaired['match_score'] == baseline['match_score']
