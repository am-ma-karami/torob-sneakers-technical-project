"""Server-owned ordinal/name resolution; the model cannot substitute another shoe."""

import re

from app.core.taxonomy import normalize
from app.services.intent_evidence import literal

ORDINALS = [
    r"اول(?:ی|ین)?|first",
    r"دوم(?:ی|ین)?|second",
    r"سوم(?:ی|ین)?|third",
    r"چهارم(?:ی|ین)?|fourth",
    r"پنجم(?:ی|ین)?|fifth",
    r"ششم|sixth",
    r"هفتم|seventh",
    r"هشتم|eighth",
    r"نهم|ninth",
]


ATTRIBUTE_TERMS = {
    "weight": r"وزن|سبک|\bweight\b|lighter|lightest",
    "drop": r"دراپ|\bdrop\b",
    "foam": r"فوم|نرم|سفت|\bfoam\b|softness|firmness",
    "width": r"عرض|پنجه|\bwidth\b|toe.box",
    "stack": r"ارتفاع|\bstack\b|heel.height",
    "breathability": r"تنفس|تهویه|breathab",
    "durability": r"دوام|سایش|durab|wear",
    "flexibility": r"انعطاف|flexib",
    "materials": r"جنس|متریال|material",
    "pros": r"نقطه قوت|نکته مثبت|\bpros\b",
    "cons": r"نقطه ضعف|نکته منفی|\bcons\b",
    "score": r"امتیاز|\bscore\b",
    "usage": r"کاربرد|استفاده|\busage\b",
    "stability": r"پایداری|stability",
    "distance": r"مسافت|distance",
    "cushioning": r"جذب ضربه|shock.absorption|cushioning",
    "stores": r"فروشگاه|درگاه|خرید|بخر|قیمت|تومان|موجودی|اصل|اصالت|های.?کپی|\bstores?\b|\bbuy\b|\bprice\b|\bstock\b",
}


def resolve(message, conversation, decision):
    if decision.kind in {"refine", "why_not"}:
        return decision
    text = literal(message)
    pending = conversation.get("pending_followup") or {}
    attributes = [key for key, pattern in ATTRIBUTE_TERMS.items() if re.search(pattern, text, re.I)]
    decision.attributes = attributes or list(pending.get("attributes", []))
    previous = bool(
        re.search(
            r"previous|سری قبلی|نتایج قبلی|پیشنهادهای قبلی|(?:گزینه|کفش|مدل).{0,16}قبلی|قبلی.{0,12}(?:گزینه|کفش|مدل)",
            text,
        )
    )
    mixed = previous and bool(re.search(r"فعلی|current|سری جدید|نتایج جدید", text))
    scope = (
        "previous"
        if previous
        else "current"
        if re.search(r"فعلی|جدید|current", text)
        else pending.get("scope", "current")
    )
    products = conversation.get("previous_products" if scope == "previous" else "current_products", [])
    positions = []
    # Full names/aliases are matched against server-owned identities first.
    normalized = normalize(message)
    named = [
        i + 1
        for i, p in enumerate(products)
        if re.search(r"(?<!\w)" + re.escape(normalize(p["name"])) + r"(?!\w)", normalized)
    ]
    hits = []
    for index, pattern in enumerate(ORDINALS, 1):
        for match in re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text):
            hits.append((match.start(), index))
    positions = [index for _, index in sorted(hits)]
    for match in re.finditer(
        r"(?:گزینه|کفش|مدل|شماره|option|shoe|model)\s*(\d+)(?:\s*(?:و|and|,)\s*(\d+))?", text
    ):
        positions.extend(int(x) for x in match.groups() if x)
    if named:
        if positions and set(positions) != set(named):
            positions = []
        else:
            positions = named
    if not positions and re.search(r"همه|همگی|these shoes|all (?:options|shoes)", text):
        positions = list(range(1, len(products) + 1))
    if not positions and re.search(r"این سه|these three", text):
        positions = [1, 2, 3]
    if not positions and re.search(r"این دو|این دوتا|این دوتا|these two|کدومشون", text):
        ids = conversation.get("comparison_targets", [])
        positions = [i + 1 for i, p in enumerate(products) if p["product_id"] in ids]
    positions = list(dict.fromkeys(positions))
    if mixed or not positions or any(i < 1 or i > len(products) for i in positions):
        if decision.kind in {"answer", "compare", "similar"}:
            decision.clarification_kind = decision.kind
        decision.kind = "clarify"
        decision.positions = []
        decision.scope = scope
        return decision
    if pending and not attributes:
        decision.attributes = pending.get("attributes", decision.attributes)
        decision.kind = pending.get("kind", "answer")
    elif decision.kind == "clarify" and (decision.attributes or re.search(r"مقایسه|compare", text)):
        decision.kind = "compare" if len(positions) > 1 else "answer"
    decision.positions = positions
    decision.scope = scope
    return decision
