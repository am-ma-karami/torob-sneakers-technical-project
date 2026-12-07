"""Seller statements and explicitly requested, low-confidence price hypotheses."""

from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.core.offer_quality import extract_quality
from app.schemas.offer_quality import PriceEstimate, PriceProposal, SellerQuality
from app.services.ai_runtime import AIQuotaExceeded
from app.services.exchange_rates import rates_from_session
from app.services.llm import structured

PRICE_PROMPT = """You provide a LOW-CONFIDENCE price-only hypothesis for a shoe listing.
Return JSON matching the schema. Input contains trusted numeric price facts, not seller proof.
original = possibly original, master_quality = possibly replica marketed as master quality,
high_copy = possibly high-copy replica. These categories are seller marketing terms, not standards.
Price alone cannot distinguish them reliably: return unknown when evidence is insufficient,
including plausible sales, old models or unusual exchange-rate/retail differences.
Never certify authenticity. Do not infer manufacturing country or quality/performance.
Do not treat MSRP as a current market price. No external knowledge of today's prices is supplied.
"""


def present_quality(row, offer_url, now=None):
    now = now or datetime.now(timezone.utc)
    if row is None or row.payload.get("source_url") != offer_url:
        return SellerQuality()
    result = extract_quality(row.payload["product_text"])
    return SellerQuality(
        **result,
        source_url=offer_url,
        captured_at=row.captured_at,
        stale=row.captured_at < now - timedelta(days=7),
    )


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
    inputs = dict(comparison, reference_kind="observed_foreign_offer_median_not_msrp")
    # Source links/merchant text belong to the UI evidence, not the model prompt.
    numeric = {key: comparison.get(key) for key in ["status", "retailers", "listing_price_toman",
        "reference_median_toman", "reference_min_toman", "reference_max_toman", "ratio", "comparison_scope"]}
    try:
        proposal = structured(PriceProposal, PRICE_PROMPT, numeric)
    except AIQuotaExceeded:
        raise
    except Exception:
        return PriceEstimate(
            status="unavailable",
            message="حدس هوش مصنوعی فعلاً در دسترس نیست؛ اطلاعات فروشگاه حفظ شده است.",
            inputs=inputs,
        )
    return PriceEstimate(
        status="estimated",
        category=proposal.category,
        inputs=inputs,
        model=get_settings().metis_model,
        message="حدس کم‌اطمینان بر اساس قیمت؛ نه تأیید اصالت. تخفیف، سال مدل و شرایط فروش می‌توانند نتیجه را تغییر دهند.",
    )
