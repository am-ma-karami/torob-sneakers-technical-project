"""Conservative, versioned Iranian snapshot eligibility; never authenticity inference."""
from decimal import Decimal

from app.core.commerce import retailer_url

VERSION = "iran-source-evidence-v1"


def assess(offer, now):
    payload = offer.payload
    reasons = []
    try:
        retailer_url(payload.get("url", ""), offer.source, offer.retailer_id)
        trusted = True
    except (ValueError, TypeError):
        trusted = False
        reasons.append("unapproved_url")
    checked, expires = offer.checked_at, offer.expires_at
    freshness = ("future" if checked and checked > now else
                 "fresh" if checked and expires and checked <= now < expires else
                 "expired" if checked else "unknown")
    if freshness != "fresh":
        reasons.append("refresh_snapshot")
    identity = payload.get("match_status") in {"reviewed_exact_model", "product_title"}
    if not identity or payload.get("url_type") != "direct_product":
        reasons.append("review_exact_identity")
    if offer.market != "iran" or offer.country != "IR":
        reasons.append("review_domestic_market")
    if offer.availability != "in_stock":
        reasons.append("verify_stock")
    toman = None
    if offer.price is not None and offer.price > 0 and offer.currency in {"IRT", "IRR"}:
        toman = Decimal(str(offer.price)) / (10 if offer.currency == "IRR" else 1)
    else:
        reasons.append("verify_price_currency")
    return dict(trusted_url=trusted, freshness=freshness, identity_reviewed=identity,
                eligible_snapshot=not reasons, price_toman=str(toman) if toman is not None else None,
                reasons=reasons)
