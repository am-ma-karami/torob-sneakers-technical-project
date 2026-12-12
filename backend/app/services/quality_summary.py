"""Read-only seller-claim aggregation. No model-level authenticity classification."""
from collections import Counter
from datetime import datetime, timedelta, timezone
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
    price_candidates = []
    for offer, evidence in domestic_evidence(session, list(grouped)):
        grouped[offer.shoe_id].append(present_quality(evidence, offer.payload['url'], now))
        if (offer.checked_at and offer.expires_at and now - timedelta(hours=24) <= offer.checked_at <= now < offer.expires_at
                and offer.availability == 'in_stock' and offer.price is not None and offer.price > 0):
            price_candidates.append(offer)
    result = {ident: summarize(values).model_dump() for ident, values in grouped.items()}
    candidates = [o for o in price_candidates if not result[o.shoe_id]['categories']]
    if candidates:
        from app.services.exchange_rates import rates_from_session
        from app.services.price_comparison import price_comparisons
        comparisons = price_comparisons(session, candidates, now=now, rates=rates_from_session(session))
        for offer in candidates:
            comparison = comparisons.get(offer.key, {})
            signal = comparison.get('signal')
            if comparison.get('status') == 'available' and signal and signal not in result[offer.shoe_id]['price_signals']:
                result[offer.shoe_id]['price_signals'].append(signal)
    return result


def attach(session, cards):
    """Refresh only displayed cards; preserve identity, order, ranking and snapshots."""
    values = summaries(session, [s['shoe_id'] for s in cards])
    for card in cards:
        card['quality_summary'] = values[card['shoe_id']]
    return cards
