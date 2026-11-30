"""Small in-process model-name matcher; never establishes product eligibility."""

import re
from difflib import SequenceMatcher

from app.core.taxonomy import normalize


def name_score(query, name):
    query, name = normalize(query), normalize(name)
    if name and name in query:
        return 1.0

    def words(text):
        return re.findall(r"[a-z]+|[0-9]+|[\u0600-\u06ff]+", text.lower())

    q, n = words(query), words(name)
    if not q or not n:
        return 0.0
    # Model generation identity is exact whenever both strings state a generation.
    q_numbers, n_numbers = {t for t in q if t.isdigit()}, {t for t in n if t.isdigit()}
    if q_numbers and n_numbers and not q_numbers.intersection(n_numbers):
        return 0.0
    overlap = len(set(q) & set(n)) / len(set(n))
    # Fuzzy matching is bounded to short name-like requests, not long descriptions.
    fuzzy = SequenceMatcher(None, " ".join(q), " ".join(n), autojunk=False).ratio() if len(q) <= 7 else 0.0
    if fuzzy < 0.65:
        fuzzy = 0.0
    return max(overlap * 0.85, fuzzy * 0.9)


def catalog_scores(query, names):
    values = [name_score(query, name) for name in names]
    # Measured improvement is only in short, recognisable model-name requests.
    # Keep the old behavior for technical/semantic descriptions.
    if len(query) <= 80 and max(values, default=0) >= 0.65:
        return values
    return [float(bool(normalize(name)) and normalize(name) in normalize(query)) for name in names]
