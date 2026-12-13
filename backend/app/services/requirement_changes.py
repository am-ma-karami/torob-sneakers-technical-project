"""Evidence for removals is field-local; a brand clause cannot clear weight."""

import re

from app.schemas.rag import FollowupDecision
from app.schemas.search import SearchIntent
from app.services.intent_evidence import literal

TERMS = {
    "budget": r"قیمت|ارزان|اقتصادی|budget|price|afford",
    "appearance": r"ظاهر|استایل|مینیمال|style|appearance|minimal|chunky",
    "brand": r"برند|brand|نایک|adidas|nike|asics",
    "category": r"دسته|دسته بندی|category|دویدن|کوه|پیاده",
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
REMOVE = r"مهم نیست|اهمیت ندارد|فرقی نداره|فرقی ندارد|حذف|نمی.?خوام|بدون محدودیت|remove|clear|doesn.t matter|not important|no.{0,15}limit|no longer|not minimalist anymore"
REPLACE = r"به جای|بجای|عوض|تغییر|جایگزین|instead|replace|change"


def clauses(message):
    return [c.strip() for c in re.split(r"[؛;،,.]|\s+(?:و|ولی|اما|and|but|however)\s+", literal(message)) if c.strip()]


def validate_removals(message, decision):
    quote = literal(decision.clear_quote)
    if not quote or quote not in literal(message):
        raise ValueError("ungrounded_requirement_removal")
    for key in [*decision.clear_hard, *decision.clear_preferences, *decision.clear_semantic]:
        field = key.split("_")[0]
        relevant = [c for c in clauses(quote) if re.search(TERMS[field], c, re.I)]
        if not relevant:
            raise ValueError("unrelated_requirement_removal")
        marker = REMOVE + "|" + REPLACE
        if key == "brand" and decision.delta.hard_filters.brand:
            marker += r"|فقط|only"
        if not any(re.search(marker, c, re.I) for c in relevant):
            raise ValueError("requirement_removal_not_explicit")


def removal_only(message, intent):
    """Only complete, unambiguous commands qualify for a free deterministic delta."""
    semantic_match = re.fullmatch(r"(?:remove|clear)(?: the)? (brand|budget|appearance) preference", message.strip(), re.I)
    if semantic_match:
        return FollowupDecision.model_validate(dict(kind="refine", clear_semantic=[semantic_match[1].lower()], clear_quote=message))
    fields = []
    for clause in clauses(message):
        match = re.fullmatch(
            r"(?:محدودیت )?(برند|وزن|دراپ)(?:(?: دیگر| دیگه| برام| برای من| هم| را))*\s+(?:مهم نیست|اهمیت ندارد|حذف کن)",
            clause,
        )
        english = re.fullmatch(r"(?:remove|clear)(?: the)? (brand|weight|drop)(?: constraint| filter| restriction)?", clause, re.I)
        if not match and not english:
            return None
        if match:
            fields.append({"برند": "brand", "وزن": "weight", "دراپ": "drop"}[match[1]])
        elif english:
            fields.append(english[1].lower())
    if not fields:
        return None
    old = SearchIntent.model_validate(intent)
    hard, soft = [], []
    for field in dict.fromkeys(fields):
        hard.extend([field] if field == "brand" else [field + "_min", field + "_max"])
        if field == "weight" and old.preferences.weight is not None:
            soft.append("weight")
    return FollowupDecision.model_validate(dict(kind="refine", clear_hard=hard, clear_preferences=soft,
        clear_quote=message, delta=SearchIntent(semantic_query="Explicit requirement removal")))
