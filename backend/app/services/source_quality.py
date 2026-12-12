"""Conservative source-based estimates, separate from product seller statements.

Profiles are manually reviewed public sources, never feed-granted trust. No network
or inference at request time; price, country and marketing names grant no trust.
"""
from datetime import date, timedelta
from urllib.parse import parse_qs, urlsplit

from app.core.commerce import retailer_url
from app.schemas.offer_quality import SourceQuality

# Reviewed 2026-12-12. Only these exact hosts; no suffix matching or marketplace
# seller inference. Keep source URLs in the response and expire reviews after90d.
PROFILES = {
    'www.adidas.de': ('adidas', 'https://www.adidas.de/en'),
    'www.asics.com': ('asics', 'https://www.asics.com/de/en-de/'),
    'www.newbalance.de': ('new balance', 'https://www.newbalance.de/en/'),
    'www.saucony.com': ('saucony', 'https://www.saucony.com/en/home'),
    'www.on.com': ('on', 'https://www.on.com/de-de/faq/security-privacy'),
    'www.merrell.com': ('merrell', 'https://www.merrell.com/US/en/home/'),
    'www.runningwarehouse.com': (None, 'https://www.runningwarehouse.com/SupportCenter/OrderInfo/'),
}
REVIEWED = date(2026, 12, 12)
REDIRECT_KEYS = {'url', 'ued', 'destination', 'redirect', 'redirect_url', 'murl'}


def source_quality(offer, brand, quality, *, today=None):
    result = SourceQuality()
    today = today or date.today()
    if (offer.market != 'foreign' or quality.category != 'unknown'
            or not REVIEWED <= today <= REVIEWED + timedelta(days=90)
            or offer.payload.get('url_type') not in {'direct_product', 'partner_redirect'}):
        return result
    try:
        url = retailer_url(offer.payload['url'], offer.source, offer.retailer_id)
        targets = [target for key, values in parse_qs(urlsplit(url).query).items()
                   if key.lower() in REDIRECT_KEYS for target in values]
        if targets:
            if len(targets) != 1:
                return result
            url = targets[0]  # The existing URL guard checks its exact destination.
        profile = PROFILES.get(urlsplit(url).hostname or '')
    except (ValueError, KeyError):
        return result
    if not profile:
        return result
    expected_brand, source = profile
    if expected_brand and (not brand or brand.casefold().strip() != expected_brand):
        return result
    return SourceQuality(
        category='original', basis='official_brand' if expected_brand else 'store_authenticity_policy',
        source_url=source, listing_target=url, reviewed_on=REVIEWED,
        message=('اصل احتمالی · برآورد از فروشگاه رسمی برند' if expected_brand
                 else 'اصل احتمالی · برآورد از سیاست اصالت فروشگاه'),
    )
