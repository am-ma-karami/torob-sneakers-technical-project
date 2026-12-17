"""Observed-price context, not a trained or calibrated authenticity classifier."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import isfinite
from statistics import median
from urllib.parse import urlsplit

from app.schemas.offer_quality import PriceCalibration, PriceQualityHypothesis
from app.services.exchange_rates import converted_price, rates_from_session

VERSION = "observed-foreign-price-median-v2"
PRICE_POLICY = PriceCalibration()


def store_group(row):
    """Coalesce feeds/subdomains, without claiming verified corporate independence."""
    host = (urlsplit(row.payload.get("url", "")).hostname or "").lower()
    if not host:
        return row.retailer_id  # Pure contract fixtures; production wrapper validates URLs.
    parts = host.removeprefix("www.").split(".")
    suffix = ".".join(parts[-2:])
    return ".".join(parts[-3:]) if suffix in {"co.uk", "com.au", "co.nz", "co.jp", "co.ir"} else suffix


def compatible(target, row):
    if row.shoe_id != target.shoe_id or row.market != "foreign" or row.variant_key != target.variant_key:
        return False
    # Missing identifiers are not proof of a style/size match. Explicit conflicts
    # are excluded; the remaining model-level scope is disclosed separately.
    for key in ["manufacturer_sku", "colorway"]:
        left, right = target.payload.get(key), row.payload.get(key)
        if left and right and str(left).casefold().replace(" ", "") != str(right).casefold().replace(" ", ""):
            return False
    return True


def attach_comparisons(session, response):
    from app.repositories.offer_quality import offers_by_keys

    rows = offers_by_keys(session, response["shoe_id"], [o["key"] for o in response["items"]])
    comparisons = price_comparisons(
        session, rows, now=datetime.now(timezone.utc), rates=rates_from_session(session)
    )
    for item in response["items"]:
        item["price_comparison"] = comparisons.get(item["key"])
    return response


def price_comparisons(session, offers, *, now, rates):
    from app.core.commerce import retailer_url
    from app.repositories.offer_quality import foreign_prices

    domestic = [o for o in offers if o.market == "iran"]
    if not domestic:
        return {}
    references = []
    for row in foreign_prices(session, list({o.shoe_id for o in domestic})):
        try:
            retailer_url(row.payload.get("url", ""), row.source, row.retailer_id)
        except (ValueError, TypeError):
            continue
        references.append(row)
    return {o.key: compare_prices(o, references, rates, now) for o in domestic}


def compare_prices(target, references, rates, now, *, convert=converted_price):
    result: dict = dict(
        calibration=PRICE_POLICY.model_dump(),
        status="insufficient_data",
        basis=VERSION,
        quality_category="unknown",
        quality_hypothesis=None,
        country=None,
        retailers=0,
        listing_price_toman=None,
        reference_median_toman=None,
        ratio=None,
        signal=None,
        comparison_scope="model_level_size_color_unverified",
        references=[],
        references_truncated=False,
        message="برای مقایسه، قیمت تازهٔ همین مدل در حداقل 3 فروشگاه خارجی با نرخ تبدیل تازه لازم است. قیمت به‌تنهایی اصل، مستر یا های‌کپی بودن را مشخص نمی‌کند.",
    )

    def fresh(row):
        return (
            row.checked_at
            and row.expires_at
            and now - timedelta(hours=24) <= row.checked_at <= now < row.expires_at
            and row.availability == "in_stock"
            and row.price is not None
            and isfinite(row.price)
            and row.price > 0
            and row.payload.get("url_type") == "direct_product"
            and row.payload.get("match_status") in {"reviewed_exact_model", "product_title"}
        )

    def price(row):
        if not fresh(row):
            return None
        quote = rates.get(row.currency)
        if quote is not None and quote.fetched_at > now:
            return None
        value = convert(row.price, row.currency, rates, now)
        if not value["price_toman"] or (value["conversion"] and value["conversion"].get("stale")):
            return None
        return value["price_toman"]

    local = price(target) if target.market == "iran" and target.currency in {"IRT", "IRR"} else None
    if local is None:
        return result
    by_retailer: dict[str, list[int]] = defaultdict(list)
    accepted = []
    for row in references:
        if not compatible(target, row):
            continue
        value = price(row)
        if value is not None:
            group = store_group(row)
            by_retailer[group].append(value)
            accepted.append((row, value, group))
    values = [median(v) for v in by_retailer.values()]
    result.update(
        retailers=len(values),
        listing_price_toman=local,
        comparison_scope="mapped_variant"
        if target.variant_key is not None
        else "model_level_size_color_unverified",
        references=[
            dict(
                retailer=row.payload.get("retailer", row.retailer_id),
                store_group=group,
                source_url=row.payload.get("url"),
                currency=row.currency,
                price_amount=str(row.price),
                price_toman=value,
                checked_at=row.checked_at.isoformat(),
                expires_at=row.expires_at.isoformat(),
                manufacturer_sku=row.payload.get("manufacturer_sku"),
                variant_key=row.variant_key,
            )
            for row, value, group in accepted[:64]
        ],
        references_truncated=len(accepted) > 64,
    )
    if len(values) < 3:
        return result
    center = median(values)
    mad = median(abs(v - center) for v in values)
    if mad / center > 0.35:
        result["message"] = "قیمت‌های خارجی پراکندگی زیادی دارند؛ برای این پیشنهاد حدس کیفیت قابل اتکا نداریم."
        return result
    ratio = local / center
    signal = (
        "far_below_reference"
        if ratio < PRICE_POLICY.low_ratio
        else "above_reference_range"
        if ratio > PRICE_POLICY.high_ratio
        else "within_reference_range"
    )
    message = {
        "far_below_reference": "قیمت خیلی پایین‌تر از مرجع است؛ نسخهٔ غیر‌اصل، تخفیف یا تفاوت کالا همگی ممکن‌اند. مستر و های‌کپی از قیمت قابل تفکیک نیستند.",
        "above_reference_range": "قیمت بالاتر از مرجع است؛ هزینهٔ واردات یا تفاوت پیشنهاد را بررسی کن. این اختلاف نشانهٔ اصالت نیست.",
        "within_reference_range": "قیمت در بازهٔ مقایسه‌ای مرجع است؛ هم‌خوانی قیمت، اصل بودن را تأیید نمی‌کند.",
    }[signal]
    return dict(
        result,
        status="available",
        quality_hypothesis=(
            PriceQualityHypothesis().model_dump() if signal == "far_below_reference" else None
        ),
        reference_median_toman=round(center),
        ratio=round(ratio, 4),
        signal=signal,
        reference_min_toman=min(values),
        reference_max_toman=max(values),
        observed_at=now.isoformat(),
        message=message,
        caveat="بازه‌های قیمتی ابتکاری و کالیبره‌نشده‌اند؛ قیمت بدون هزینهٔ حمل/گمرک است. تطبیق دقیق سایز/رنگ، استقلال حقوقی فروشگاه‌ها و اصالت کالاها تأیید نشده است.",
        fx=[
            dict(
                currency=currency,
                source=quote.source,
                source_url=quote.source_url,
                fetched_at=quote.fetched_at.isoformat(),
                rate_toman_per_unit=str(quote.toman_per_unit),
            )
            for currency, quote in rates.items()
            if any(r.currency == currency for r, _, _ in accepted)
        ],
    )
