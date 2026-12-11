"""Read-only seller-claim aggregation. No model-level authenticity classification."""
from collections import Counter
from datetime import datetime, timezone
from typing import Literal

from app.repositories.offer_quality import domestic_evidence
from app.schemas.offer_quality import DeclaredCategory, QualitySummary, SellerQuality
from app.services.offer_quality import present_quality

VERSION = 'listing-evidence-summary-v1'
DECLARED: tuple[Literal['original', 'master_quality', 'high_copy', 'other'], ...] = (
    'original', 'master_quality', 'high_copy', 'other',
)


def summarize(qualities):
    counts = Counter(q.category for q in qualities if not q.stale)
    categories = [DeclaredCategory(category=key, listings=counts[key]) for key in DECLARED if counts[key]]
    return QualitySummary(
        status='mixed' if len(categories) > 1 else 'declared' if categories else 'unknown',
        categories=categories, total_listings=len(qualities),
        unknown_listings=sum(q.stale or q.category == 'unknown' for q in qualities),
        conflicting_listings=counts['conflicting'], stale_listings=sum(q.stale for q in qualities),
    )


def summaries(session, shoe_ids, *, now=None):
    now = now or datetime.now(timezone.utc)
    grouped: dict[int, list[SellerQuality]] = {ident: [] for ident in shoe_ids}
    for offer, evidence in domestic_evidence(session, list(grouped)):
        grouped[offer.shoe_id].append(present_quality(evidence, offer.payload['url'], now))
    return {ident: summarize(values).model_dump() for ident, values in grouped.items()}


def attach(session, cards):
    """Refresh only displayed cards; preserve identity, order, ranking and snapshots."""
    values = summaries(session, [s['shoe_id'] for s in cards])
    for card in cards:
        card['quality_summary'] = values[card['shoe_id']]
    return cards
