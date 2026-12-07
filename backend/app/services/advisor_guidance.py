"""Conservative local recovery and a bounded user-question policy; no provider/tools."""

import re

from app.core.taxonomy import normalize
from app.schemas.search import SearchIntent
from app.services.intent_evidence import CATEGORY_TERMS, literal, negated_quote
from app.services.search_intent import PREFERENCE_EVIDENCE, validate_intent

MAX_QUESTIONS = 3


def literal_recovery(message, brands):
    """Use only positive literal evidence; never adopt rejected model fields.

    Ambiguous numeric/negative/medical requests remain unverified, not silently
    relaxed. This is a conservative fallback, not another unconstrained interpreter.
    """
    hard: dict = {}
    prefs: dict = {}
    evidence: dict = {}
    categories = []
    for key, pattern in CATEGORY_TERMS.items():
        hit = re.search(pattern, literal(message), re.I)
        if hit and not negated_quote(hit[0], message, pattern):
            categories.append((key, hit[0]))
    if len(categories) == 1:
        hard["category"] = [categories[0][0]]
        evidence["hard_filters.category"] = categories[0][1]
    for key, values in PREFERENCE_EVIDENCE.items():
        matches = [
            (value, hit[0])
            for value, pattern in values.items()
            if (hit := re.search(pattern, literal(message), re.I))
            and not negated_quote(hit[0], message, pattern)
        ]
        if len(matches) == 1:
            prefs[key] = matches[0][0]
            evidence["preferences." + key] = matches[0][1]
    text = normalize(message)
    found = [b for b in brands if re.search(r"(?<!\w)" + re.escape(normalize(b)) + r"(?!\w)", text)]
    if len(found) == 1 and not re.search(r"بدون|نمی|نباش|\bnot\b|\bwithout\b", text):
        if not re.search(r"(?:ترجیحا|preferably|prefer)\s+" + re.escape(normalize(found[0])), text):
            hard["brand"] = found
            # Exact message is a literal quote, normalized aliases still validated.
            evidence["hard_filters.brand"] = message
    unsupported = []
    remainder = literal(message)
    for field, keyword, units in [
        ("weight", r"وزن(?:ش)?|weight", r"گرم|g|grams?"),
        ("drop", r"دراپ|drop", r"میلی\s?متر|mm"),
    ]:
        pattern = (
            r"(?:"
            + keyword
            + r")\s+(حداکثر|حداقل|کمتر از|بیشتر از|at most|at least|under|over)\s+(\d+(?:\.\d+)?)\s*(?:"
            + units
            + r")\b"
        )
        for hit in re.finditer(pattern, literal(message), re.I):
            if re.search(r"ترجیح|prefer", literal(message)[max(0, hit.start() - 20) : hit.start()]):
                continue
            side = "max" if hit[1] in {"حداکثر", "کمتر از", "at most", "under"} else "min"
            key = field + "_" + side
            hard[key] = float(hit[2])
            hard[key + "_exclusive"] = hit[1] in {"کمتر از", "بیشتر از", "under", "over"}
            evidence["hard_filters." + key] = hit[0]
            remainder = remainder.replace(hit[0], "", 1)
    remainder = re.sub(r"(?:سایز|size)\s*\d+(?:\.[05])?", "", remainder)
    if re.search(r"درمان|درد|\bcure\b|\bpain\b|\d|[۰-۹٠-٩]|بدون|\bwithout\b", remainder):
        unsupported = [message]
    raw = dict(
        hard_filters=hard,
        preferences=prefs,
        semantic_query=message,
        evidence=evidence,
        unsupported_requirements=unsupported,
    )
    try:
        return validate_intent(raw, message, brands)
    except ValueError:
        return SearchIntent(semantic_query=message, unsupported_requirements=[message])


def cap_question(conversation):
    if not conversation.get("guided") or not conversation.get("question"):
        return
    count = conversation.get("clarification_count", 0)
    if count < MAX_QUESTIONS:
        conversation["clarification_count"] = count + 1
    else:
        kind = conversation["question"].get("kind")
        conversation["question"] = None
        if kind in {"activity", "priority"}:
            conversation["phase"] = "review"
            conversation["preference_answered"] = True
            return
        conversation["phase"] = "clarifying"
        # Preserve evidence/needs and end with useful limits rather than another
        # retry question or an unsupported promise that all needs were satisfied.
        conversation["messages"] = [
            *conversation["messages"],
            dict(
                role="assistant",
                content="نمی‌خوام با سؤال‌های بیشتر خسته‌ات کنم. نیازهایی که گفتی حفظ شده‌اند؛ "
                "برای بخش تأییدنشده هنوز پیشنهاد قابل اتکا ندارم. می‌تونی خلاصهٔ نیازها را ساده‌تر کنی "
                "یا از جست‌وجوی دستی برای دیدن و مقایسهٔ مدل‌ها استفاده کنی.",
            ),
        ][-32:]
