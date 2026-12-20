"""Bounded semantic checks for explicit source spans; never model-generated SQL."""

import re
import unicodedata

from app.core.taxonomy import normalize

DAILY_WEAR = (
    r"all[ -]day|تمام روز|روزمره|\beveryday\b|\b(?:daily|every\s+day)\s+(?:wear|use)\b|"
    r"(?:روزانه|هر\s*روز)\s+(?:(?:بتونم|برای|مصرف)\s+)?"
    r"(?:بپوش(?:م|یم)|پوشیدن|می\s*پوش(?:م|یم)|استفاده(?!\s+نمی)(?:\s+کن(?:م|یم))?)"
)
AFFORDABILITY = r"ارزان|ارزون|اقتصادی|گرون\s+نباش|قیمت(?:ش|شم)?[^،;.]{0,20}(?:زیاد|بالا)\s+نباش|\bcheap\b|\baffordable\b|\blow price\b"


CATEGORY_TERMS = {
    "running-shoes": r"running|دویدن|دويدن",
    "walking-shoes": r"walking|پیاده",
    "sneakers": r"sneaker|روزمره|casual|" + DAILY_WEAR,
    "training-shoes": r"training|gym|باشگاه|تمرین",
    "basketball-shoes": r"basketball|بسکتبال",
    "tennis-shoes": r"tennis|تنیس",
    "hiking-shoes": r"hiking|trail|طبیعت|کوه",
    "hiking-boots": r"boot|بوت",
    "hiking-sandals": r"sandal|صندل",
    "track-spikes": r"spike|دو و میدانی|دوومیدانی",
    "cross-country-shoes": r"cross.country|صحرانوردی",
}


def literal(text):
    text = unicodedata.normalize("NFKC", text).translate(
        str.maketrans("يىك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫", "ییک01234567890123456789.")
    )
    return " ".join(text.casefold().replace("\u200c", " ").split())


def price_only_requirement(clause):
    """Conservative UI classification, never price eligibility or constraint removal.

    Unknown/mixed clauses retain the generic unsupported guard. Recognition only
    chooses a clearer question; consent is still needed before omitting any clause.
    """
    tokens = re.findall(r"[^\W_]+", literal(clause), re.UNICODE)
    anchors = set(("price prices cost budget cheap affordable inexpensive قیمت قیمتش قیمتشم بودجه ارزان ارزون اقتصادی "
                   "toman tomans rial rials irr irt usd dollar dollars euro euros تومان تومن ریال دلار یورو").split())
    allowed = anchors | set((
        "a an the low lower high higher too not no more less than under below above over "
        "at most maximum max minimum min within limited to of is be should must reasonable "
        "toman tomans rial rials irr usd dollar dollars euro euros million billion thousand "
        "قیمتشون قیمتشان هزینه گرون گران کم کمتر زیاد نباشه نباشد باشه باشد زیر بالای "
        "حداکثر حداقل سقف از تا به تومان تومن ریال دلار یورو میلیون میلیارد هزار "
        "و نه خیلی برای میخوام میخواهم می خوام خواهم می خوایم هم ش"
    ).split())
    return bool(anchors.intersection(tokens)) and len(tokens) <= 40 and all(
        token in allowed or token.isdecimal() for token in tokens
    )


def source_quote(quote, message):
    return bool(normalize(quote)) and literal(quote) in literal(message)


def negated_quote(quote, message, pattern):
    text = literal(message)
    needle = literal(quote)
    start = text.find(needle)
    if start < 0:
        return True
    hit = re.search(pattern, needle, re.I)
    position = start + (hit.start() if hit else 0)
    end = start + (hit.end() if hit else len(needle))
    before = text[max(0, position - 24) : position]
    after = text[end : end + 20]
    return bool(
        re.search(r"(?:نه|بدون|not|without|avoid)\s*$", before, re.I)
        or re.search(r"نمی\s?خوام\s*$", before)
        or re.match(r"\s*(?:نباش|نمی\s?خوام|نمی\s?خواهم)", after)
    )


def check_category(values, quote):
    for category in values:
        if not re.search(CATEGORY_TERMS.get(category, r"(?!)"), normalize(quote), re.I):
            raise ValueError("Category contradicts source activity")


def length_target(message, position):
    """Identify the named length dimension; millimetres alone never imply drop."""
    before = literal(message[:position])[-100:]
    markers = list(
        re.finditer(
            r"\bdrop\b|دراپ(?:ش)?|\b(?:height|stack|width|length|forefoot|heel)\b|ارتفاع|عرض|طول|ضخامت|پنجه|پاشنه",
            before,
            re.I,
        )
    )
    if not markers:
        after = literal(message[position:])[:65]
        if re.match(
            r"-?\d+(?:[.,]\d+)?\s*(?:mm|cm|millimeters?|centimeters?|میلی.?متر|سانتی.?متر)\s+(?:drop\b|دراپ)",
            after,
            re.I,
        ):
            return "drop"
        return None
    return "drop" if re.fullmatch(r"drop|دراپ(?:ش)?", markers[-1][0], re.I) else "other"


def check_numeric_direction(message, hard):
    text = literal(message)
    comparator = r"no more than|no less than|at most|at least|less than|more than|maximum|minimum|under|below|above|over|حداکثر|حداقل|کمتر از|بیشتر از|زیر|بالای"
    units = r"kilograms?|grams?|kg|g|millimeters?|centimeters?|mm|cm|کیلوگرم|کیلو|گرم|میلی.?متر|سانتی.?متر"
    pattern = (
        r"(?P<op>"
        + comparator
        + r")(?P<middle>[^\n;،\d+-]{0,40})(?P<number>-?\d+(?:[.,]\d+)?)\s*(?P<unit>"
        + units
        + r")\b"
    )
    for match in re.finditer(pattern, text, re.I):
        context = text[max(0, match.start() - 30) : match.end() + 20]
        if re.search(r"prefer|ترجیح", context) and not re.search(r"must|باید|حداکثر|حداقل|نباش", context):
            continue
        op, unit = match["op"], match["unit"]
        prefix = "weight" if re.fullmatch(r"kilograms?|grams?|kg|g|کیلوگرم|کیلو|گرم", unit, re.I) else "drop"
        if prefix == "drop" and length_target(text, match.start("number")) != "drop":
            continue
        factor = (
            1000
            if re.search(r"kg|kilogram|کیلو", unit)
            else 10
            if re.search(r"cm|centimeter|سانتی", unit)
            else 1
        )
        value = float(match["number"].replace(",", ".")) * factor
        upper = bool(
            re.fullmatch(r"no more than|at most|maximum|less than|under|below|حداکثر|کمتر از|زیر", op)
        )
        inclusive = bool(
            re.fullmatch(r"no more than|no less than|at most|at least|maximum|minimum|حداکثر|حداقل", op)
        )
        negated_before = re.search(
            r"\b(?:not|never)(?:\s+weigh(?:s|ing)?)?\s*$",
            text[max(0, match.start() - 35) : match.start()],
            re.I,
        )
        if negated_before or re.search(r"نباش|نشه|نمی.?خوام", text[match.end() : match.end() + 18]):
            upper = not upper
            inclusive = True
        key = prefix + ("_max" if upper else "_min")
        if getattr(hard, key) != value or getattr(hard, key + "_exclusive") == inclusive:
            raise ValueError("Explicit numeric clause was omitted or changed")


def preserve_unsupported_lengths(message, intent):
    """Keep explicit unsupported dimensions without misbinding them to drop."""
    text = literal(message)
    pattern = (
        r"(?:حداکثر|حداقل|کمتر از|بیشتر از|زیر|بالای|at most|at least|less than|more than|under|above|maximum|minimum)"
        r"[^\n;،\d]{0,30}-?\d+(?:[.,]\d+)?\s*(?:mm|cm|millimeters?|centimeters?|میلی.?متر|سانتی.?متر)\b"
    )
    for match in re.finditer(pattern, text, re.I):
        number = re.search(r"-?\d", match[0])
        if number is None or length_target(text, match.start() + number.start()) != "other":
            continue
        clause = text[max(0, match.start() - 35) : match.end()].strip()
        if not any(clause in literal(v) for v in intent.unsupported_requirements):
            if len(intent.unsupported_requirements) >= 10:
                raise ValueError("Too many unsupported requirements to preserve")
            intent.unsupported_requirements.append(clause)


def preserve_unsupported_prices(message, intent):
    """Retain literal monetary bounds when a provider omits their limitation.

    This does not parse a price filter or infer a budget from affordability. Only
    explicit numeric comparisons with currency are recovered; soft or withdrawn
    wishes remain semantic preferences. Existing price limitations are preserved.
    """
    text = literal(message)
    comparator = (
        r"no more than|no less than|at most|at least|less than|more than|up to|"
        r"maximum|minimum|under|below|above|over|حداکثر|حداقل|کمتر از|بیشتر از|زیر|بالای"
    )
    currency = r"تومان|تومن|ریال|دلار|یورو|tomans?|rials?|dollars?|euros?|irr|irt|usd"
    pattern = (
        r"(?:(?:قیمت(?:ش)?|بودجه|price|budget|cost)\s+)?(?:" + comparator + r")\s*"
        r"\d+(?:[.,]\d+)?\s*(?:(?:میلیون|میلیارد|هزار|million|billion|thousand)\s*)?"
        r"(?:" + currency + r")\b(?:\s+(?:نباشه|نباشد|نشه))?"
    )
    for match in re.finditer(pattern, text, re.I):
        before = text[max(0, match.start() - 30):match.start()]
        after = text[match.end():match.end() + 40]
        if re.search(r"(?:ترجیحا|ترجیحاً|preferably)\s*$", before, re.I):
            continue
        if re.match(r"\s*(?:مهم نیست|اهمیت ندارد|لازم نیست|does not matter|is not required)", after, re.I):
            continue
        # A mixed unsupported clause may already contain the price limitation.
        # Do not rewrite/split it or duplicate a translated monetary statement.
        if any(re.search(currency, literal(clause), re.I) and re.search(r"\d", literal(clause))
               for clause in intent.unsupported_requirements):
            continue
        if len(intent.unsupported_requirements) >= 10:
            raise ValueError("Too many unsupported requirements to preserve")
        intent.unsupported_requirements.append(match[0])


def check_medical_omission(message, unsupported):
    medical = r"درمان|تضمین.{0,30}آسیب|cure|treat.{0,20}pain|prevent.{0,20}injur"
    if re.search(medical, message, re.I) and re.search(r"حتما|حتماً|باید|تضمین|must|guarantee", message, re.I):
        if not any(re.search(medical, clause, re.I) for clause in unsupported):
            raise ValueError("Unverifiable mandatory medical requirement was omitted")
