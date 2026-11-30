"""Scoped result-reference routing and explicit requirement patches."""

import re

from sqlalchemy import func, or_, select

from app.core.taxonomy import normalize
from app.models.catalog import Shoe
from app.schemas.rag import FollowupDecision
from app.schemas.search import SearchIntent
from app.services.advisor_references import resolve
from app.services.ai_prompts import ROUTE
from app.services.intent_evidence import literal
from app.services.llm import structured
from app.services.search_intent import intent_instructions, validate_intent


def route(message, conversation, brands):
    # A completely explicit removal-only command needs no generative interpretation.
    clauses = [x.strip() for x in re.split(r"[؛;،,.]", literal(message)) if x.strip()]
    pure_brand_removal = r"(?:محدودیت )?برند(?: دیگر| دیگه)?(?: را)?\s+(?:مهم نیست|اهمیت ندارد|حذف کن)|(?:remove|clear)(?: the)? brand(?: constraint| filter| restriction)?"
    if clauses and all(re.fullmatch(pure_brand_removal, clause, re.I) for clause in clauses):
        return FollowupDecision(
            kind="refine",
            clear_hard=["brand"],
            clear_quote=message,
            delta=SearchIntent(semantic_query="Remove the brand constraint only"),
        )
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
            (decision.clear_hard or decision.clear_preferences)
            and not decision.delta.semantic_query.strip()
            and not (
                decision.delta.hard_filters.active()
                or decision.delta.preferences.model_dump(exclude_none=True, exclude={"priorities"})
            )
        ):
            decision.delta.semantic_query = "Explicit requirement removal"
        decision.delta = validate_intent(decision.delta.model_dump(), message, brands)
        if decision.clear_hard or decision.clear_preferences:
            quote = decision.clear_quote
            if not quote or normalize(quote) not in normalize(message):
                raise ValueError("ungrounded_requirement_removal")
            terms = {
                "brand": r"برند|brand|نایک|adidas|nike|asics|فقط|only",
                "category": r"برای|دسته|دویدن|کوه|پیاده|running|walking|category",
                "weight": r"وزن|گرم|weight|grams?",
                "drop": r"دراپ|drop",
                "width": r"پنجه|عرض|width|roomy|toe",
                "cushion": r"فوم|نرم|سفت|foam",
                "surface": r"مسیر|آسفالت|تریل|road|trail",
                "usage": r"کاربرد|استفاده|usage",
                "breathability": r"تنفس|breath",
                "durability": r"دوام|durab",
                "flexibility": r"انعطاف|flexib",
                "cushioning": r"ضربه|cushion",
            }
            if any(
                not re.search(terms.get(key.split("_")[0], r"(?!)"), quote, re.I)
                for key in [*decision.clear_hard, *decision.clear_preferences]
            ):
                raise ValueError("unrelated_requirement_removal")
            removal = r"مهم نیست|اهمیت ندارد|فرقی نداره|فرقی ندارد|حذف|نمی.?خوام|بدون محدودیت|remove|doesn.t matter|not important|no.{0,15}limit"
            replacement = r"به جای|بجای|عوض|تغییر|جایگزین|instead|replace|change"
            for key in [*decision.clear_hard, *decision.clear_preferences]:
                marker = removal + "|" + replacement + (r"|فقط|only" if key == "brand" else "")
                if not re.search(marker, quote, re.I):
                    raise ValueError("requirement_removal_not_explicit")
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
    # Removed/changed requirements must not survive in the semantic query.
    values["semantic_query"] = "Footwear matching confirmed structured requirements"
    return SearchIntent.model_validate(values)
