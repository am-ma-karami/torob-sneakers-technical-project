"""Normalize active semantic wishes by source spans, independently of punctuation."""

import re

from app.schemas.search import SemanticPreferences, UnresolvedSemanticPreference
from app.services.intent_evidence import literal

DIMENSIONS = ("brand", "budget", "appearance")
BUDGET = re.compile(
    r"\b(?:affordable|cheap|budget[ -]friendly|economical|low[ -]cost)\b|ارزان|ارزون|اقتصادی|کم[ ‌-]?هزینه",
    re.I,
)
APPEARANCE = re.compile(
    r"(?:(?:appearance|style|look|ظاهر|استایل)\s*[:=]?\s*)?"
    r"(?:\b(?:minimalist|minimal|chunky|bulky|sleek|retro|vintage)\b|مینیمال|حجیم|درشت|ساده)"
    r"(?:\s+(?:appearance|style|look|ظاهر|استایل))?",
    re.I,
)
OUTFIT = re.compile(
    r"(?:goes?|matches?)\s+with\s+(?:any|every)\s+outfit|به\s+هر\s+استایل[ی]?\s+(?:بیاد|بخوره)", re.I
)
BRAND_PREFIX = re.compile(
    r"\b(?:preferably|preferred brand(?: is)?|brand preference(?: is)?)\b|ترجیح(?:اً|ا| می[ ‌]?دهم| می[ ‌]?دم)?(?:\s+(?:برند|من))?",
    re.I,
)
BRAND_STOP = re.compile(
    r"[,;،؛.!?]|\b(?:and|but|with|for|on|under|over|at|weighing|shoes?|walking|running|breathable|waterproof)\b|\s(?:و|ولی|برای|با|باشه|باشد)\s",
    re.I,
)
CUES = {
    "brand": r"\bbrand\b|برند|ترجیح",
    "budget": r"\bbudget\b|\bprice\b|بودجه|قیمت",
    "appearance": r"\bappearance\b|\bstyle\b|\baesthetic\b|ظاهر|استایل",
}
SENTINELS = {
    "Explicit requirement removal",
    "Footwear matching confirmed structured requirements",
    "Footwear matching verified structured preferences",
}


def _clean(text):
    # Only grammatical separators left after recognized spans are removed.
    text = re.sub(r"\b(?:and|but|with|instead of|anymore)\b|به جای|بجای", " ", text, flags=re.I)
    text = re.sub(r"(?<!\w)(?:و|ولی|اما|با|باشه|باشد|دیگر|دیگه)(?!\w)", " ", text)
    return re.sub(r"\s+", " ", text).strip(" ,;،؛:.")


def _negated(text, start, end):
    before = literal(text[:start])
    after = literal(text[end:])
    return bool(
        re.search(r"(?:\bnot|\bwithout|no longer|instead of|به جای|بجای|بدون)\s*$", before)
        or re.match(r"^\s*(?:نیست|نباشه|نباشد|نمی خوا[هم]|نمی خوام)(?:\s|$)", after)
    )


def _unresolved(text, dimensions):
    return UnresolvedSemanticPreference(text=text[:500], dimensions=list(dimensions))


def _parse(text, *, hint=None):
    text = text.translate(str.maketrans("يك", "یک"))
    result = SemanticPreferences(version=2)
    if not text.strip() or text in SENTINELS:
        return result
    spans = []
    for dimension, pattern in [("budget", BUDGET), ("appearance", APPEARANCE), ("appearance", OUTFIT)]:
        for match in pattern.finditer(text):
            if dimension == "appearance" and re.match(
                r"\s+(?:cushioning|support|padding|drop)\b", text[match.end() :], re.I
            ):
                continue
            spans.append((match.start(), match.end(), dimension, match.group()))
    for prefix in BRAND_PREFIX.finditer(text):
        end = len(text)
        stop = BRAND_STOP.search(text, prefix.end())
        if stop:
            end = stop.start()
        end = min([a for a, _, _, _ in spans if a >= prefix.end()] + [end])
        name = text[prefix.end() : end].strip(" :=،;,")
        name = re.sub(r"^(?:از\s+)?برند\s+", "", name)
        if name and len(name) <= 120 and not re.search(r"\bor\b|\sیا\s", name, re.I):
            spans.append((prefix.start(), end, "brand", name))
        else:
            result.unresolved.append(_unresolved(text[prefix.start() : end], ["brand"]))
            spans.append((prefix.start(), end, "brand", ""))
    # Legacy separated fields are explicitly soft. Bare canonical hard-brand names
    # in general context continue to belong to SQL, not a new preferred-brand wish.
    if hint == "brand" and not spans and not re.search(r"[,;،؛]|\bor\b|\sیا\s", text, re.I):
        if re.search(r"\bnot\b|\bwithout\b|نمی|نباش", text, re.I):
            result.unresolved.append(_unresolved(text, ["brand"]))
            return result
        return SemanticPreferences(version=2, brand=text.strip())
    covered = [False] * len(text)
    positives: dict[str, list[str]] = {key: [] for key in DIMENSIONS}
    for start, end, dimension, value in spans:
        covered[start:end] = [True] * (end - start)
        if not value:
            continue
        if _negated(text, start, end):
            result.negated = SemanticPreferences.model_validate(
                {"negated": {**result.negated, dimension: value}}
            ).negated
            result.cleared = SemanticPreferences.model_validate(
                {"cleared": list(dict.fromkeys([*result.cleared, dimension]))}
            ).cleared
            # Include the local negation so it cannot become free residual context.
            negative_prefix = re.search(
                r"(?:not|without|no longer|instead of|به جای|بجای|بدون)\s*$", text[:start], re.I
            )
            if negative_prefix:
                covered[negative_prefix.start() : start] = [True] * (start - negative_prefix.start())
            suffix = re.match(r"\s*(?:نیست|نباشه|نباشد|نمی[ ‌]?خوا[هم]|نمی[ ‌]?خوام)", text[end:])
            if suffix:
                covered[end : end + suffix.end()] = [True] * suffix.end()
        else:
            positives[dimension].append(value.strip())
    for dimension, values in positives.items():
        unique = list(dict.fromkeys(values))
        if len(unique) == 1:
            setattr(result, dimension, unique[0])
            result.cleared = [key for key in result.cleared if key != dimension]
        elif unique:
            result.unresolved.append(_unresolved(text, [dimension]))
    residual = re.sub(r"\s+", " ", "".join(" " if flag else ch for ch, flag in zip(text, covered))).strip(
        " ,;،؛:."
    )
    # Numeric phrases are handled by the existing explicit hard-removal contract.
    # Unknown style/price/brand wording stays available for clarification and never
    # leaks into retrieval beside a different typed value.
    uncertain = [key for key, pattern in CUES.items() if re.search(pattern, residual, re.I)]
    if uncertain or len(residual) > 500:
        uncertain_text = residual
        if len(uncertain) == 1:
            cue = re.search(CUES[uncertain[0]], residual, re.I)
            boundaries = list(
                re.finditer(
                    r"\b(?:with|having)\b|(?<!\w)با(?!\w)", residual[: cue.start()] if cue else "", re.I
                )
            )
            if boundaries:
                boundary = boundaries[-1].start()
                safe = _clean(residual[:boundary])
                if len(safe) <= 500:
                    result.context = safe
                    uncertain_text = residual[boundary:]
        result.unresolved.append(_unresolved(uncertain_text, uncertain or ["context"]))
    else:
        result.context = _clean(residual)
    return result


def _resolve_ambiguities(items, addressed):
    remaining = []
    for item in items:
        dimensions = [key for key in item.dimensions if key not in addressed]
        if dimensions:
            remaining.append(item.model_copy(update={"dimensions": dimensions}))
    return remaining


def wishes(intent):
    """Lazy normalization touches only the current intent, never result snapshots."""
    stored = intent.semantic_preferences
    if stored is None:
        return _parse(intent.semantic_query)
    result = _parse(stored.context)
    result.unresolved = [*stored.unresolved, *result.unresolved]
    for key in DIMENSIONS:
        value = getattr(stored, key)
        if value is not None:
            parsed = _parse(value, hint=key)
            for field in DIMENSIONS:
                if getattr(parsed, field) is not None and (field == key or getattr(stored, field) is None):
                    setattr(result, field, getattr(parsed, field))
                    result.cleared = [key for key in result.cleared if key != field]
                    result.unresolved = _resolve_ambiguities(result.unresolved, [field])
            result.cleared = list(dict.fromkeys([*result.cleared, *parsed.cleared]))
            result.unresolved.extend(parsed.unresolved)
            if parsed.context:
                # A legacy slot containing unknown prose is not silently discarded.
                result.unresolved.append(_unresolved(parsed.context, [key]))
    result.negated.update(stored.negated)
    result.cleared = list(dict.fromkeys([*result.cleared, *stored.cleared]))
    for key in result.cleared:
        setattr(result, key, None)
    result.unresolved = _resolve_ambiguities(result.unresolved, result.cleared)
    return _bounded(result)


def _bounded(value):
    unique = {(item.text, tuple(item.dimensions)): item for item in value.unresolved}
    value.unresolved = list(unique.values())[:4]
    return SemanticPreferences.model_validate(value.model_dump())


def render(value):
    brand = "preferably " + value.brand if value.brand else ""
    return "; ".join(part for part in [brand, value.budget, value.appearance, value.context] if part)


def remove(intent, *, dimensions=(), hard=(), soft=()):
    """Remove field-local meaning, retaining separable residual requirements."""
    value = wishes(intent)
    for key in dimensions:
        setattr(value, key, None)
        value.negated.pop(key, None)
    value.cleared = list(dict.fromkeys([*value.cleared, *dimensions]))
    value.unresolved = _resolve_ambiguities(value.unresolved, dimensions)
    for key in hard:
        old = getattr(intent.hard_filters, key)
        if key == "brand":
            for name in old:
                value.context = re.sub(
                    r"(?<!\w)" + re.escape(name) + r"(?!\w)", "", value.context, flags=re.I
                )
        elif old is not None and key.startswith(("weight_", "drop_")):
            unit = (
                r"(?:grams?|g|گرم)"
                if key.startswith("weight_")
                else r"(?:mm|millimet(?:er|re)s?|میلی[ ‌]?متر)"
            )
            number = rf"{old:g}"
            pattern = (
                r"(?:(?:at most|at least|under|over|below|above|less than|more than|حداکثر|حداقل|زیر|بالای)\s*)?"
                + re.escape(number)
                + r"\s*"
                + unit
            )
            value.context = re.sub(pattern, "", value.context, flags=re.I)
    from app.services.search_intent import PREFERENCE_EVIDENCE

    for key in soft:
        old = getattr(intent.preferences, key)
        if old is not None:
            value.context = re.sub(PREFERENCE_EVIDENCE[key][old], "", value.context, flags=re.I)
    value.context = _clean(value.context)
    return value


def _same_wish(dimension, current, target):
    if dimension == "budget":
        return True
    if dimension == "appearance":
        for pattern in [r"minimal|مینیمال|ساده", r"chunky|bulky|حجیم|درشت", r"retro", r"vintage", r"sleek"]:
            if re.search(pattern, current, re.I) and re.search(pattern, target, re.I):
                return True
    return literal(current) == literal(target)


def merge(old, incoming):
    previous, delta = wishes(old), wishes(incoming)
    addressed = set()
    for key in DIMENSIONS:
        value = getattr(delta, key)
        if value is not None:
            setattr(previous, key, value)
            previous.cleared = [field for field in previous.cleared if field != key]
            addressed.add(key)
        elif key in delta.cleared:
            target = delta.negated.get(key)
            current = getattr(previous, key)
            if target and current and not _same_wish(key, current, target):
                continue
            if not target or current:
                addressed.add(key)
            setattr(previous, key, None)
            previous.cleared = list(dict.fromkeys([*previous.cleared, key]))
    previous.negated.update(delta.negated)
    previous.unresolved = [*_resolve_ambiguities(previous.unresolved, addressed), *delta.unresolved]
    from app.services.search_intent import PREFERENCE_EVIDENCE

    for key, old_value in old.preferences.model_dump(exclude_none=True, exclude={"priorities"}).items():
        new_value = getattr(incoming.preferences, key)
        if new_value is not None and new_value != old_value:
            previous.context = re.sub(
                PREFERENCE_EVIDENCE[key][old_value], "", previous.context, flags=re.I
            ).strip()
    contexts = list(
        dict.fromkeys(
            part.strip()
            for value in [previous.context, delta.context]
            for part in value.split(";")
            if part.strip()
        )
    )
    combined = "; ".join(contexts)
    if len(combined) <= 500:
        previous.context = combined
    else:
        previous.unresolved.append(_unresolved(delta.context, ["context"]))
    return _bounded(previous)


def clear_evidence(evidence, dimensions):
    result = dict(evidence)
    if dimensions:
        result.pop("semantic_query", None)
    aliases = {
        "brand": {"brand_preference", "preferred_brand"},
        "budget": {"budget", "affordability"},
        "appearance": {"appearance", "style"},
    }
    for key in dimensions:
        for name in {"semantic_preferences." + key, "semantic." + key, *aliases[key]}:
            result.pop(name, None)
    return result
