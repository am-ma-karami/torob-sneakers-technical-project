"""Manually declared stock/currency/identity boundaries; no source HTTP or paid AI."""

import json

import pytest
from app.importers.snapshot_parser import parse_snapshot

URL = "https://redkicks.ir/product/dv1237-001/"


def page(items):
    return (
        '<h1>Nike Motiva DV1237-001</h1><script type="application/ld+json">' + json.dumps(items) + "</script>"
    )


def product(price="150000000", currency="IRR", stock="InStock", **kw):
    return dict(
        {
            "@type": "Product",
            "name": "Nike Motiva DV1237-001",
            "sku": "DV1237-001",
            "offers": {
                "@type": "Offer",
                "url": URL,
                "price": price,
                "priceCurrency": currency,
                "availability": "https://schema.org/" + stock,
            },
        },
        **kw,
    )


def test_product_price_stock_and_currency_come_from_matching_structured_offer():
    result = parse_snapshot(page([product(), product("1", name="Different model")]), URL)
    assert (
        result["price"] == "150000000"
        and result["currency"] == "IRR"
        and result["availability"] == "in_stock"
    )
    assert result["source_sku"] == "DV1237-001" and result["inventory"] == []


def test_a_single_available_size_does_not_make_out_of_stock_sizes_available():
    result = parse_snapshot(page([product(stock="OutOfStock"), product(stock="InStock")]), URL)
    assert result["availability"] == "in_stock" and result["inventory"] == []
    assert result["sizes_available_raw"] == []  # No inferred size system or stock.


@pytest.mark.parametrize(
    "items",
    [
        [product("NaN")],
        [product("0")],
        [product(currency="TOMAN")],
        [product(offers={"@type": "AggregateOffer", "lowPrice": "100", "highPrice": "200"})],
        [product(name="Nike Motiva 2")],
        [
            product(
                offers={
                    "@type": "Offer",
                    "url": "https://redkicks.ir/product/other/",
                    "price": "1",
                    "priceCurrency": "IRR",
                }
            )
        ],
        [product("100"), product("200")],
    ],
)
def test_ambiguous_prices_unrelated_products_ranges_and_bad_units_are_rejected(items):
    with pytest.raises(ValueError):
        parse_snapshot(page(items), URL)


def test_all_out_of_stock_is_retained_and_unknown_is_not_invented_stock():
    assert parse_snapshot(page([product(stock="OutOfStock")]), URL)["availability"] == "out_of_stock"
    assert parse_snapshot(page([product(stock="PreOrder")]), URL)["availability"] == "unknown"


def test_product_short_description_is_scoped_away_from_related_marketing():
    body = (
        page([product()])
        + '<div class="woocommerce-product-details__short-description">کیفیت: های کپی ویتنام</div><div class="related"><div class="woocommerce-product-details__short-description">کیفیت: اصل</div></div>'
    )
    result = parse_snapshot(body, URL)
    assert "های کپی ویتنام" in result["product_text"]
    assert "کیفیت: اصل" not in result["product_text"]


def test_same_heading_refresh_is_partial_idempotent_and_preserves_older_observations(store):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace

    from app.importers.refresh_stores import apply_capture, prepare
    from app.models.catalog import Offer, OfferObservation, Shoe
    from app.schemas.offers import OfferInput
    from app.services.offers import map_product, refresh_offers
    from sqlalchemy import func, select

    session = store[0]
    shoe = session.get(Shoe, 40586)
    now = datetime.now(timezone.utc)
    map_product(session, "ShoeStoreLinks", "snapshot-test", shoe.id)
    row = OfferInput(
        source="ShoeStoreLinks",
        source_product_id="snapshot-test",
        external_id="snapshot-test",
        retailer="ردکیکس",
        retailer_id="redkicks",
        market="iran",
        country="IR",
        url=URL,
        price="1000000",
        currency="IRT",
        checked_at=now - timedelta(hours=2),
        availability="in_stock",
        url_type="direct_product",
        match_status="reviewed_exact_model",
        store_product_title="Nike Motiva DV1237-001",
    )
    refresh_offers(
        session, shoe.id, row.source, [row.model_dump(mode="json", exclude={"key", "price_amount"})]
    )
    capture = dict(shoe_id=shoe.id, offer_key=row.key, source_url=URL, captured_at=now.isoformat())
    offer = session.get(Offer, (shoe.id, row.key))
    before = session.scalar(select(func.count()).select_from(OfferObservation))
    for _ in range(2):
        apply_capture(session, offer, shoe, capture, page([product(stock="OutOfStock")]))
    session.refresh(offer)
    assert offer.availability == "out_of_stock" and offer.price == 150000000 and offer.currency == "IRR"
    assert session.scalar(select(func.count()).select_from(OfferObservation)) == before + 1
    with pytest.raises(ValueError, match="heading"):
        apply_capture(session, offer, shoe, capture, page([product()]).replace("Nike", "Different Nike"))
    imported = SimpleNamespace(market="iran", retailer_id="shikpoush.com")
    with pytest.raises(ValueError, match="domestic_inventory"):
        prepare(imported, shoe, capture, page([product()]))


def test_duplicate_mobile_heading_is_not_concatenated_into_product_identity():
    body = page([product()]) + "<h1>Nike Motiva DV1237-001</h1>"
    assert parse_snapshot(body, URL)["product_title"] == "Nike Motiva DV1237-001"


def test_capture_hash_checks_exact_crlf_bytes_and_detects_tampering(tmp_path):
    import hashlib

    from app.importers.refresh_stores import captured_body

    raw = b"<h1>product</h1>\r\n<div>price</div>\r\n"
    (tmp_path / "key.html").write_bytes(raw)
    record = dict(capture=dict(offer_key="key"), page_hash=hashlib.sha256(raw).hexdigest())
    assert captured_body(tmp_path, record).encode() == raw
    (tmp_path / "key.html").write_bytes(raw + b"changed")
    with pytest.raises(ValueError, match="capture_hash"):
        captured_body(tmp_path, record)


def test_structured_brand_prefix_can_differ_from_the_visible_heading():
    body=page([product(name='Nike Motiva DV1237-001',brand={'@type':'Brand','name':'Nike'})]).replace('<h1>Nike Motiva','<h1>Motiva')
    assert parse_snapshot(body,URL)['price']=='150000000'


def test_refresh_queue_rotates_failures_behind_unattempted_listings(tmp_path):
    from app.importers.refresh_stores import load_attempts, prioritize
    a, b = 'a' * 64, 'b' * 64
    path = tmp_path / 'attempts.json'
    path.write_text(json.dumps({a: '2026-01-01T00:00:00+00:00'}))
    offers = [dict(key=a), dict(key=b)]
    assert prioritize(offers, load_attempts(path), 1) == [dict(key=b)]
    path.write_text(json.dumps({a: '9999-01-01T00:00:00+00:00'}))
    with pytest.raises(ValueError, match='time'):
        load_attempts(path)


def test_source_audit_reuses_one_verified_client_per_retailer(tmp_path,monkeypatch):
    from contextlib import contextmanager

    import httpx
    from app.importers import quality_pages
    clients=[]
    class Client:
        def __init__(self,**options):
            assert options['follow_redirects'] is False and options['trust_env'] is False
            clients.append(self)
            self.closed=False
        def __enter__(self):return self
        def __exit__(self,*_):self.closed=True
        @contextmanager
        def stream(self,method,url):
            yield httpx.Response(200,headers={'content-type':'text/html'},content=b'<h1>Product</h1>',request=httpx.Request(method,url))
    monkeypatch.setattr(quality_pages.httpx,'Client',Client)
    monkeypatch.setattr(quality_pages.socket,'getaddrinfo',lambda *_a,**_k:[(2,1,6,'',('8.8.8.8',443))])
    offers=[dict(shoe_id=1,key=key,source='ShoeStoreLinks',retailer_id='redkicks',url=URL) for key in ['a'*64,'b'*64]]
    result=quality_pages.audit_pages(offers,tmp_path)
    assert result['needs_identity_review']==2
    assert len(clients)==1 and clients[0].closed
