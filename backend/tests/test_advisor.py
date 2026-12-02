from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from app.main import app
from app.models.advisor import AdvisorSession
from app.schemas.search import HardFilters, Preferences, SearchIntent
from app.services import advisor_graph, advisor_intent, recommendations
from app.services.search_intent import IntentUnavailable
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session


def post(client, state, *, action="message", message="", choice="", identifier=None):
    return client.post("/api/advisor/turn", json=dict(request_id=str(identifier or uuid4()),
        version=state["version"], action=action, message=message, choice=choice))


def intent(*, category=None, weight=None, brand=None, preferences=None, unsupported=None):
    return SearchIntent(hard_filters=HardFilters.model_validate(dict(
        category=[category] if category else [], brand=[brand] if brand else [], weight_max=weight)),
        preferences=Preferences.model_validate(preferences or {}), semantic_query="running footwear",
        unsupported_requirements=unsupported or [])


def test_guided_flow_clarifies_reviews_and_searches_only_after_confirm(client, monkeypatch):
    seen = []
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: seen.append(args) or intent(category="running-shoes"))
    state = client.get("/api/advisor/session").json()
    assert state["phase"] == "collecting" and state["version"] == 0 and not seen
    state = post(client, state, message="برای دویدن").json()
    assert state["phase"] == "clarifying" and state["question"]["kind"] == "priority"
    assert state["result"] is None and len(seen) == 1
    state = post(client, state, action="choice", choice="light").json()
    assert state["phase"] == "review" and state["requirements"]["hard_filters"]["category"] == ["running-shoes"]
    assert state["requirements"]["preferences"]["weight"] == "light" and len(seen) == 1
    from app.services import search
    monkeypatch.setattr(search, "query_vector", lambda *args: [1.] + [0.] * 511)
    original = recommendations.search
    called = []
    def tracked(*args, **kwargs):
        called.append(kwargs)
        return original(*args, **kwargs)
    monkeypatch.setattr(recommendations, "search", tracked)
    state = post(client, state, action="confirm").json()
    assert state["phase"] == "results" and state["result"]["items"]
    assert len(called) == 1 and len(seen) == 1
    assert isinstance(called[0]["validated_intent"], SearchIntent)
    assert client.get("/api/advisor/session").json() == state


def test_missing_activity_asks_one_question_and_respects_no_preference(client, monkeypatch):
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: SearchIntent(semantic_query="shoes"))
    state = post(client, client.get("/api/advisor/session").json(), message="کفش میخوام").json()
    assert state["question"]["kind"] == "activity"
    state = post(client, state, action="choice", choice="walking-shoes").json()
    assert state["question"]["kind"] == "priority"
    state = post(client, state, action="choice", choice="none").json()
    assert state["phase"] == "review" and state["requirements"]["preferences"] == {}


def test_later_answers_preserve_hard_constraints_and_preference_removal_is_explicit(client, monkeypatch):
    answers = iter([intent(weight=250), intent(category="running-shoes", preferences={"width": "wide"})])
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: next(answers))
    state = post(client, client.get("/api/advisor/session").json(), message="حداکثر وزن 250 گرم").json()
    assert state["question"]["kind"] == "activity"
    state = post(client, state, message="برای دویدن با پنجه جادار").json()
    assert state["phase"] == "review" and state["requirements"]["hard_filters"]["weight_max"] == 250
    state = post(client, state, action="choice", choice="remove:pref:width").json()
    assert state["requirements"]["hard_filters"]["weight_max"] == 250
    assert "width" not in state["requirements"]["preferences"]
    state = post(client, state, action="choice", choice="remove:hard:weight_max").json()
    assert "weight_max" not in state["requirements"]["hard_filters"]


def test_conflicting_brands_block_confirm_until_explicit_resolution(client, monkeypatch):
    answers = iter([intent(category="running-shoes", brand="Nike", weight=250), intent(brand="adidas")])
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: next(answers))
    state = post(client, client.get("/api/advisor/session").json(), message="Nike").json()
    state = post(client, state, message="adidas").json()
    assert state["phase"] == "conflict" and state["conflicts"][0]["field"] == "brand"
    assert post(client, state, action="confirm").status_code == 409
    state = post(client, state, action="choice", choice="use_incoming").json()
    assert state["phase"] == "review"
    assert state["requirements"]["hard_filters"]["brand"] == ["adidas"]
    assert state["requirements"]["hard_filters"]["weight_max"] == 250


def test_numeric_conflict_does_not_silently_relax_old_constraint(client, monkeypatch):
    second = intent()
    second.hard_filters = HardFilters(weight_min=300)
    answers = iter([intent(category="running-shoes", weight=200), second])
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: next(answers))
    state = post(client, client.get("/api/advisor/session").json(), message="200g max").json()
    state = post(client, state, message="300g min").json()
    assert state["phase"] == "conflict" and state["requirements"]["hard_filters"]["weight_max"] == 200
    state = post(client, state, action="choice", choice="keep_previous").json()
    assert state["requirements"]["hard_filters"]["weight_max"] == 200
    assert "weight_min" not in state["requirements"]["hard_filters"]


def test_unsupported_claim_requires_explicit_omission(client, monkeypatch):
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: intent(category="running-shoes", weight=250,
        unsupported=["تضمین درمان درد"]))
    state = post(client, client.get("/api/advisor/session").json(), message="درمان درد").json()
    assert state["question"]["kind"] == "unsupported"
    assert post(client, state, action="confirm").status_code == 409
    state = post(client, state, action="choice", choice="omit_unsupported").json()
    assert state["phase"] == "review" and not state["requirements"]["unsupported_requirements"]


def test_price_wish_explains_actual_limit_and_requires_explicit_consent(client, monkeypatch):
    answers = iter([intent(category="hiking-shoes", brand="Nike", weight=250,
                           preferences={"cushion": "soft"}), intent(unsupported=["A low price"])])
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: next(answers))
    state = post(client, client.get("/api/advisor/session").json(), message="نایکی برای کوه تا250گرم و نرم").json()
    state = post(client, state, message="قیمتشم میخوام زیاد نباشه").json()
    assert state["question"]["kind"] == "price_unverified"
    assert "فیلتر قیمت" in state["question"]["text"]
    assert state["requirements"]["unsupported_requirements"] == ["A low price"]
    assert state["result"] is None
    assert post(client, state, action="confirm").status_code == 409
    assert state["question"]["choices"] == [dict(id="omit_unsupported", label="ادامه بدون فیلتر قیمت")]
    state = post(client, state, action="choice", choice="omit_unsupported").json()
    assert state["phase"] == "review"
    assert state["requirements"]["hard_filters"] == dict(category=["hiking-shoes"], brand=["Nike"], weight_max=250.0)
    assert state["requirements"]["preferences"] == dict(cushion="soft")
    assert not state["requirements"]["unsupported_requirements"]
    assert state["result"] is None  # It still needs normal review/confirm before retrieval.


@pytest.mark.parametrize("clauses", [
    ["A low price", "guaranteed pain relief"], ["low price and pain relief"],
    ["price under 5 million toman", "سایز۴۲ حتماً موجود"],
])
def test_price_guidance_does_not_hide_unrelated_unsupported_requirements(client, monkeypatch, clauses):
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: intent(
        category="hiking-shoes", preferences={"cushion": "soft"}, unsupported=clauses))
    state = post(client, client.get("/api/advisor/session").json(), message="ارزان باشه و شرایط دیگه هم رعایت بشه").json()
    assert state["question"]["kind"] == "unsupported"
    assert state["requirements"]["unsupported_requirements"] == clauses
    assert post(client, state, action="confirm").status_code == 409


@pytest.mark.parametrize("answer", ["بله", "آره", "باشه", "ادامه بده", "yes"])
def test_price_consent_can_be_answered_in_chat_without_another_model_call(client, monkeypatch, answer):
    calls = []

    def extract(*args):
        calls.append(args)
        return intent(category="hiking-shoes", weight=250, preferences={"cushion": "soft"},
                      unsupported=["A low price"])

    monkeypatch.setattr(advisor_graph, "extract_turn", extract)
    state = post(client, client.get("/api/advisor/session").json(), message="نرم و ارزان برای کوه تا250گرم").json()
    assert state["question"]["kind"] == "price_unverified"
    state = post(client, state, message=answer).json()
    assert len(calls) == 1
    assert state["phase"] == "review" and not state["requirements"]["unsupported_requirements"]
    assert state["requirements"]["hard_filters"]["weight_max"] == 250
    assert state["requirements"]["preferences"]["cushion"] == "soft"


@pytest.mark.parametrize("answer", ["نه", "بله ولی قیمت زیر پنج میلیون باشه", "yes but must cure pain"])
def test_price_consent_does_not_swallow_negative_or_qualified_answers(client, monkeypatch, answer):
    calls = []

    def extract(*args):
        calls.append(args)
        return intent(category="hiking-shoes", preferences={"cushion": "soft"}, unsupported=["A low price"])

    monkeypatch.setattr(advisor_graph, "extract_turn", extract)
    state = post(client, client.get("/api/advisor/session").json(), message="کفش ارزان برای کوه").json()
    state = post(client, state, message=answer).json()
    assert len(calls) == 2  # A nontrivial answer still goes through normal validated interpretation.
    assert state["phase"] == "clarifying" and state["requirements"]["unsupported_requirements"]


def test_duplicate_request_is_idempotent_and_old_revisions_conflict(client, monkeypatch):
    called = []
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: called.append(1) or intent(category="running-shoes", weight=250))
    initial = client.get("/api/advisor/session").json()
    identifier = uuid4()
    one = post(client, initial, message="running 250g", identifier=identifier)
    two = post(client, initial, message="running 250g", identifier=identifier)
    assert one.json() == two.json() and len(called) == 1
    assert post(client, initial, message="different", identifier=identifier).status_code == 409
    assert post(client, initial, message="stale").status_code == 409


def test_provider_failure_keeps_state_and_does_not_leak_details(client, monkeypatch):
    initial = client.get("/api/advisor/session").json()
    def fail(*args):
        raise IntentUnavailable("private provider detail")
    monkeypatch.setattr(advisor_graph, "extract_turn", fail)
    response = post(client, initial, message="running")
    assert response.status_code == 503 and "private" not in response.text
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/advisor/session").json() == initial


def test_cookie_isolation_expiry_and_payload_security(client, store, monkeypatch):
    response = client.get("/api/advisor/session")
    assert "HttpOnly" in response.headers["set-cookie"] and "SameSite=strict" in response.headers["set-cookie"]
    state = response.json()
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: intent(category="running-shoes", weight=250))
    state = post(client, state, message="running 250").json()
    with TestClient(app) as stranger:
        other = stranger.get("/api/advisor/session").json()
        assert other["version"] == 0 and other["requirements"]["hard_filters"] == {}
        assert post(stranger, state, action="confirm").status_code == 409
    assert post(client, state, message="x").status_code != 422
    response = client.post("/api/advisor/turn", json={"version": 0, "request_id": str(uuid4()), "message": "x", "intent": {}})
    assert response.status_code == 422
    assert client.post("/api/advisor/turn", headers={"Origin": "https://untrusted.example"},
        json={"version": 0, "request_id": str(uuid4()), "message": "x"}).status_code == 403
    rows = list(store[0].scalars(select(AdvisorSession)))
    for row in rows:
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    store[0].commit()
    assert post(client, state, action="confirm").status_code == 410
    assert client.get("/api/advisor/session").json()["version"] == 0


def test_invalid_choices_turn_cap_and_reset(client, store):
    state = client.get("/api/advisor/session").json()
    assert post(client, state, action="confirm").status_code == 409
    assert post(client, state, action="choice", choice="invented").status_code == 409
    row = store[0].scalar(select(AdvisorSession))
    row.state = {**row.state, "turns": 24}
    store[0].commit()
    assert post(client, state, message="running").status_code == 409
    reset = post(client, state, action="reset").json()
    assert reset["version"] == 1 and reset["phase"] == "collecting" and reset["turns_remaining"] == 24


def test_concurrent_turn_is_rejected_without_waiting(client, store):
    state = client.get("/api/advisor/session").json()
    with Session(store[0].bind) as other:
        other.scalar(select(AdvisorSession).with_for_update())
        assert post(client, state, message="running").status_code == 409
        other.rollback()


@pytest.mark.parametrize("message,hard", [("حداکثر وزن ۲۵۰ گرم", {"weight_max": 250}),
                                           ("Weight no more than 250 grams", {"weight_max": 250})])
def test_langchain_adapter_uses_schema_and_current_turn_evidence(monkeypatch, message, hard):
    from app.core.config import Settings
    seen = []
    class FakeModel:
        def __init__(self, **options):
            seen.append(options)
        def with_structured_output(self, schema, **options):
            assert schema is SearchIntent and options["method"] == "json_mode"
            return self
        def invoke(self, messages):
            assert message in messages[1].content
            return SearchIntent(hard_filters=HardFilters.model_validate(hard), semantic_query="light shoes",
                                evidence={"hard_filters.weight_max": message})
    monkeypatch.setattr("app.services.llm.ChatOpenAI", FakeModel)
    monkeypatch.setattr("app.services.llm.get_settings", lambda: Settings(_env_file=None, metis_model="gpt-6-luna", metis_api_key=SecretStr("test-only")))
    result = advisor_intent.extract_turn(message, {}, None, ["Nike"])
    assert result.hard_filters.weight_max == 250
    assert seen[0]["max_completion_tokens"] == 4000 and seen[0]["max_retries"] == 0


def test_explicit_no_preference_text_finishes_clarification_without_another_model_call(client, monkeypatch):
    calls = []
    monkeypatch.setattr(advisor_graph, "extract_turn", lambda *args: calls.append(1) or intent(category="running-shoes"))
    state = post(client, client.get("/api/advisor/session").json(), message="running").json()
    assert state["question"]["kind"] == "priority"
    state = post(client, state, message="ترجیح خاصی ندارم").json()
    assert state["phase"] == "review" and len(calls) == 1
    assert state["requirements"]["preferences"] == {}
