"""Manually authored source-quality decisions; geography never proves authenticity."""
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from app.schemas.offer_quality import SellerQuality
from app.services.source_quality import source_quality


def listing(url='https://www.adidas.de/product/ABC123.html', **kw):
    fields = dict(market='foreign', source='RunRepeat', retailer_id='581',
                  payload={'url': url, 'url_type': 'direct_product'})
    fields.update(kw)
    return SimpleNamespace(**fields)


@pytest.mark.parametrize('url,brand,expected', [
    ('https://www.adidas.de/product/ABC123.html', 'adidas', 'original'),
    ('https://www.adidas.de/product/ABC123.html', 'Nike', 'unknown'),
    ('https://www.adidas.de.evil.example/product', 'adidas', 'unknown'),
    ('https://www.adidas.de@evil.example/product', 'adidas', 'unknown'),
    ('http://www.adidas.de/product', 'adidas', 'unknown'),
    ('https://www.awin1.com/click?id=123', 'adidas', 'unknown'),
    ('https://www.awin1.com/click?ued=https%3A%2F%2Fwww.adidas.de%2Fproduct%2FABC123.html', 'adidas', 'original'),
    ('https://www.awin1.com/click?ued=https%3A%2F%2Fevil.example%2Fproduct', 'adidas', 'unknown'),
    ('https://www.awin1.com/click?ued=https%3A%2F%2Fwww.adidas.de%2Fp1&url=https%3A%2F%2Fwww.adidas.de%2Fp2', 'adidas', 'unknown'),
])
def test_exact_source_and_brand_decisions(url, brand, expected):
    result = source_quality(listing(url), brand, SellerQuality(), today=date(2026, 12, 12))
    assert result.category == expected
    assert result.authentication == 'unverified'
    assert 'country' not in result.model_dump() and 'confidence' not in result.model_dump()
    if expected == 'original':
        assert result.basis == 'official_brand' and result.source_url == 'https://www.adidas.de/en'
        assert 'احتمالی' in result.message


@pytest.mark.parametrize('market,retailer,url', [
    ('foreign', '69', 'https://www.amazon.de/product/test'),
    ('foreign', '280', 'https://www.ebay.de/item/test'),
    ('iran', '581', 'https://www.adidas.de/product/test'),
    ('foreign', 'unknown', 'https://www.adidas.de/product/test'),
])
def test_marketplaces_country_or_spoofed_identity_cannot_grant_quality(market, retailer, url):
    assert source_quality(listing(url, market=market, retailer_id=retailer), 'adidas', SellerQuality()).category == 'unknown'


@pytest.mark.parametrize('category', ['original', 'master_quality', 'high_copy', 'conflicting'])
def test_source_estimate_does_not_override_product_seller_evidence(category):
    assert source_quality(listing(), 'adidas', SellerQuality(category=category)).category == 'unknown'


def test_review_expiry_and_model_listing_abstain():
    assert source_quality(listing(), 'adidas', SellerQuality(), today=date(2027, 3, 13)).category == 'unknown'
    assert source_quality(listing(), 'adidas', SellerQuality(), today=date(2026, 12, 11)).category == 'unknown'
    assert source_quality(listing(payload={'url': 'https://www.adidas.de/search', 'url_type': 'model_listing'}), 'adidas', SellerQuality()).category == 'unknown'


def test_api_uses_canonical_brand_and_keeps_source_estimate_separate(client, store, monkeypatch):
    # Keep this API fixture fresh independently of calendar time; expiry has its own fixed-date gold.
    monkeypatch.setattr("app.services.source_quality.REVIEWED", datetime.now(timezone.utc).date())
    session = store[0]
    from app.schemas.offers import OfferInput
    from app.services.offers import map_product, refresh_offers
    map_product(session, 'RunRepeat', 'official-test', 40586)
    row = OfferInput(source='RunRepeat', external_id='official-test', source_product_id='official-test',
        retailer_id='581', retailer='adidas', market='foreign', country='DE', currency='EUR',
        price='150', url='https://www.adidas.de/product/ABC123.html', url_type='direct_product')
    refresh_offers(session, 40586, 'RunRepeat', [row.model_dump(mode='json', exclude={'key', 'price_amount'})])
    session.commit()
    response = client.get('/api/shoes/adidas-adizero-evo-sl/offers?market=foreign&page_size=48').json()
    item = next(o for o in response['items'] if o['key'] == row.key)
    assert item['source_quality']['category'] == 'original'
    assert item['quality']['category'] == 'unknown'
    assert item['source_quality']['authentication'] == 'unverified'


def test_store_policy_is_separate_from_product_declaration_and_marketplace_trust():
    offer = listing('https://www.runningwarehouse.com/product/test.html', source='ShoeStoreLinks', retailer_id='runningwarehouse')
    result = source_quality(offer, 'Nike', SellerQuality(), today=date(2026, 12, 12))
    assert result.category == 'original' and result.basis == 'store_authenticity_policy'
    assert result.source_url == 'https://www.runningwarehouse.com/SupportCenter/OrderInfo/'
    assert result.reviewed_on == date(2026, 12, 12)
    assert result.authentication == 'unverified'
