"""Fixed-input production-node evaluation with request-local fake downstream ports."""

import json
from copy import deepcopy

from app.schemas.rag import FollowupDecision
from app.schemas.search import SearchIntent
from app.services import advisor_graph


def evaluate(inp, expected):
    if not 1 <= len(inp["steps"]) <= 12:
        raise ValueError("semantic_eval_step_bound")
    c = advisor_graph.initial_state(guided=True)
    c["intent"] = SearchIntent.model_validate(inp["old"]).model_dump()
    c["result_requirements"] = deepcopy(c["intent"])
    c["previous_requirements"] = SearchIntent(semantic_query="Previous firm running shoes").model_dump()
    original_history = deepcopy(c["previous_requirements"])
    original_result = deepcopy(c["result_requirements"])
    for step in inp["steps"]:
        c["followup"] = FollowupDecision.model_validate(step["decision"]).model_dump()
        c = advisor_graph.refine_search(
            {"conversation": c, "request": {"message": step["message"]}}, {"configurable": {"session": None}}
        )["conversation"]
    intent = SearchIntent.model_validate(c["intent"])
    semantic = intent.semantic_preferences
    if semantic is None:
        raise ValueError("missing_semantic_state")
    slots = {key: getattr(semantic, key) for key in ("brand", "budget", "appearance")}
    active = "; ".join(
        [
            intent.semantic_query,
            semantic.context,
            *[v for v in slots.values() if v],
            *[v for k, v in intent.evidence.items() if k.startswith("semantic")],
        ]
    )
    history_preserved = (
        c["previous_requirements"] == original_history and c["result_requirements"] == original_result
    )
    calls = {}

    def search(session, request, encoder, **kwargs):
        calls["query"] = request.q
        calls["intent"] = kwargs["validated_intent"].model_dump()
        return {"items": [], "status": "ok"}

    def shopping(session, result, query):
        calls["shopping"] = query
        return result

    c["phase"] = "review"
    try:
        c = advisor_graph.recommend(
            {"conversation": c},
            {
                "configurable": {
                    "session": None,
                    "recommendation_search": search,
                    "shopping_annotator": shopping,
                }
            },
        )["conversation"]
    except advisor_graph.InvalidTurn:
        if not semantic.unresolved:
            raise
    propagated = bool(calls) and calls["query"] == intent.semantic_query == calls["shopping"]
    if propagated:
        propagated = calls["intent"] == intent.model_dump()
        history_preserved &= c["previous_requirements"] == original_result
    actual = dict(
        intent.model_dump(),
        hard=intent.hard_filters.active(),
        semantic_slots=slots,
        semantic_unresolved=bool(semantic.unresolved),
        downstream_consistent=propagated,
        history_preserved=history_preserved,
        downstream=calls,
    )
    checks = dict(
        hard=actual["hard"] == expected["hard"],
        preferences=intent.preferences.model_dump(exclude_none=True, exclude={"priorities"})
        == expected["preferences"],
        conflict=bool(c["conflicts"]) == expected["conflict"],
        semantic_contains=all(term in active for term in expected["semantic_contains"]),
        semantic_absent=all(term not in active for term in expected["semantic_absent"]),
        semantic_slots=slots == expected["semantic_slots"],
        semantic_unresolved=bool(semantic.unresolved) == expected["semantic_unresolved"],
        residual_contains=all(term in semantic.context for term in expected["residual_contains"]),
        state_bounded=len(intent.semantic_query) <= 1800
        and len(semantic.context) <= 500
        and len(json.dumps(intent.model_dump(), ensure_ascii=False)) <= 6000,
        history_preserved=history_preserved,
        downstream_consistent=propagated == expected["downstream_consistent"],
    )
    return checks, actual
