"""Seller statements and explicitly requested, low-confidence price hypotheses."""

from datetime import datetime, timezone

from app.core.offer_quality import reviewed_declaration
from app.schemas.offer_quality import PriceEstimate, SellerQuality
from app.services.exchange_rates import rates_from_session


def present_quality(row, offer_url, now=None):
    return SellerQuality(**reviewed_declaration(row,offer_url,now))


def estimate_price_quality(session, offer, shoe):
    now = datetime.now(timezone.utc)
    # Seller declarations stay separate. A requested price hypothesis must use
    # the same numeric evidence whether or not a seller made a quality claim.
    # Use actual same-model foreign offers, never the historical catalog MSRP.
    from app.services.price_comparison import price_comparisons

    comparison = price_comparisons(session, [offer], now=now, rates=rates_from_session(session)).get(
        offer.key
    )
    if not comparison or comparison["status"] != "available":
        return PriceEstimate(
            status="insufficient_data",
            message=(comparison or {}).get(
                "message",
                "قیمت‌های تازه و قابل‌مقایسه کافی نیستند؛ کیفیت اعلام‌شدهٔ فروشنده جداگانه حفظ شده است.",
            ),
        )
    return price_hypothesis(comparison)


def price_hypothesis(comparison):
    """Only called after the independent comparator admits sufficient numeric facts."""
    inputs = dict(comparison, reference_kind="observed_foreign_offer_median_not_msrp")
    return PriceEstimate(
        status="estimated", category="unknown", inputs=inputs,
        message="تحلیل آماری قیمت؛ قیمت به‌تنهایی اصالت، مستر یا های‌کپی بودن را مشخص نمی‌کند.",
    )
