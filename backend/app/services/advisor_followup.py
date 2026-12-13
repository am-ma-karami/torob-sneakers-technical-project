"""Scoped result-reference routing and explicit requirement patches."""

import re

from sqlalchemy import func, or_, select

from app.core.observability import timed
from app.core.taxonomy import normalize
from app.models.catalog import Shoe
from app.schemas.rag import FollowupDecision
from app.schemas.search import SearchIntent
from app.services.advisor_references import resolve
from app.services.ai_prompts import ROUTE
from app.services.llm import structured
from app.services.requirement_changes import removal_only, validate_removals
from app.services.search_intent import intent_instructions, validate_intent


@timed("followup_routing")
def route(message, conversation, brands):
    direct = removal_only(message, conversation["intent"])
    if direct:
        return direct
    # Pure factual questions and pending ordinal answers do not need a model.
    question = re.search(r"چقدر|چنده|کدام|کدوم|کجا|مقایسه|تفاوت|فرق|\?|؟|how much|how heavy|which|where|compare|difference", message, re.I)
    change = re.search(r"می.?خوا[هم]|میخوام|میخواهم|باید|باشه|باشد|حداکثر|حداقل|زیر|کمتر از|بیشتر از|want|need|must|instead|remove|clear|حذف", message, re.I)
    if (question or conversation.get("pending_followup")) and not change:
        kind = "compare" if re.search(r"مقایسه|compare|فرق|تفاوت|difference", message, re.I) else "answer"
        resolved = resolve(message, conversation, FollowupDecision.model_validate({"kind": kind}))
        if resolved.positions and (resolved.attributes or kind == "compare"):
            return resolved
    lists = {
        key: [
            dict(product_id=x.get("product_id", x.get("shoe_id")), name=x["name"], position=i + 1)
            for i, x in enumerate(conversation.get(key, []))
        ]
        for key in ("current_products", "previous_products")
    }
    decision = structured(
        FollowupDecision,
        ROUTE,
        dict(
            CURRENT_MESSAGE=message,
            CURRENT_RESULTS=lists["current_products"],
            PREVIOUS_RESULTS=lists["previous_products"],
            RECENT_COMPARISON=conversation.get("comparison_targets", []),
            PENDING_FOLLOWUP=conversation.get("pending_followup"),
            CONFIRMED_REQUIREMENTS=conversation["intent"],
            INTENT_RULES=intent_instructions(brands),
        ),
    )
    if decision.kind in {"refine", "similar"}:
        if (
            (decision.clear_hard or decision.clear_preferences or decision.clear_semantic)
            and not decision.delta.semantic_query.strip()
            and not (
                decision.delta.hard_filters.active()
                or decision.delta.preferences.model_dump(exclude_none=True, exclude={"priorities"})
            )
        ):
            decision.delta.semantic_query = "Explicit requirement removal"
        decision.delta = validate_intent(decision.delta.model_dump(), message, brands)
        if decision.clear_hard or decision.clear_preferences or decision.clear_semantic:
            validate_removals(message, decision)
    if decision.catalog_name and normalize(decision.catalog_name) not in normalize(message):
        raise ValueError("ungrounded_product_name")
    return resolve(message, conversation, decision)


def targets(conversation, decision):
    products = conversation.get(
        "previous_products" if decision.scope == "previous" else "current_products", []
    )
    if not products:
        return []
    positions = list(dict.fromkeys(decision.positions))
    if any(i < 1 or i > len(products) for i in positions):
        return []
    if not positions:
        if decision.catalog_name:
            products = [x for x in products if normalize(decision.catalog_name) in normalize(x["name"])]
            return [x.get("product_id", x.get("shoe_id")) for x in products] if len(products) == 1 else []
        return []
    return [products[i - 1].get("product_id", products[i - 1].get("shoe_id")) for i in positions]


def catalog_target(session, name):
    if not name.strip():
        return None
    products = list(
        session.scalars(
            select(Shoe)
            .where(
                or_(
                    func.lower(Shoe.name).contains(name.lower(), autoescape=True),
                    func.lower(Shoe.name).contains(normalize(name), autoescape=True),
                )
            )
            .limit(6)
        )
    )
    exact = [x for x in products if normalize(x.name) == normalize(name)]
    return exact[0] if len(exact) == 1 else products[0] if len(products) == 1 else None


def patch(old, decision):
    values = old.model_dump()
    for key in decision.clear_hard:
        values["hard_filters"][key] = [] if key in {"brand", "category"} else None
        if key + "_exclusive" in values["hard_filters"]:
            values["hard_filters"][key + "_exclusive"] = False
    for key in decision.clear_preferences:
        values["preferences"][key] = None
        values["preferences"]["priorities"].pop(key, None)
    for key in decision.clear_hard:
        values["evidence"].pop("hard_filters." + key, None)
    for key in decision.clear_preferences:
        values["evidence"].pop("preferences." + key, None)
        values["evidence"].pop("priorities." + key, None)
    # Removed requirements must not survive in the semantic query.
    from app.services.semantic_preferences import clear_evidence, remove, render
    semantic = remove(old, dimensions=decision.clear_semantic, hard=decision.clear_hard, soft=decision.clear_preferences)
    values["evidence"] = clear_evidence(values["evidence"], decision.clear_semantic)
    values["semantic_preferences"] = semantic.model_dump()
    values["semantic_query"] = render(semantic)
    return SearchIntent.model_validate(values)
