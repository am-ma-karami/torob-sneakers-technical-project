"""Hand-written product statements and expected decisions, not generated labels."""
from datetime import datetime, timedelta, timezone

import pytest
from app.core.offer_quality import extract_quality
from app.importers.offer_quality import export_queue, import_captures
from app.models.catalog import ExchangeRate, Offer, OfferQualityEvidence, Shoe
from app.repositories.offer_quality import latest_evidence
from app.schemas.offer_quality import PriceProposal
from app.schemas.offers import OfferInput
from app.services.offer_quality import estimate_price_quality, present_quality
from app.services.offers import map_product, refresh_offers
from sqlalchemy import func, select


@pytest.mark.parametrize("text,category,country", [
    ("کیفیت: اصل", "original", None),
    ("اصالت: اورجینال", "original", None),
    ("کفش اصل", "original", None),
    ("تضمین اصالت", "original", None),
    ("کیفیت: original", "original", None),
    ("Adidas Originals Samba", "unknown", None),
    ("طرح اصل", "unknown", None),
    ("کیفیت: غیر اصل", "unknown", None),
    ("این کفش اصل نیست", "unknown", None),
    ("not genuine", "unknown", None),
    ("کیفیت: مستر کوالیتی ویتنام", "master_quality", "VN"),
    ("مسترکوالیتی", "master_quality", None),
    ("Master Quality Vietnam", "master_quality", "VN"),
    ("کیفیت: های کپی چین", "high_copy", "CN"),
    ("های‌کپی ویتنام", "high_copy", "VN"),
    ("high-copy made in China", "high_copy", "CN"),
    ("کیفیت: های کپی\nکشور سازنده: ویتنام", "high_copy", "VN"),
    ("هایکپی ویتنام یا چین", "high_copy", None),
    ("هایکپی\nبرند آمریکایی", "high_copy", None),
    ("محصول اورجینال\nکشور تولید: چین", "original", "CN"),
    ("تولید داخل", "other", None),
    ("ساخت ایران", "other", "IR"),
    ("قیمت: ۲۰۰۰۰۰۰ تومان", "unknown", None),
    ("کیفیت: اصل\nکیفیت: های کپی", "conflicting", None),
    ("مسترکوالیتی نیست؛ کیفیت: اصل", "original", None),
    ("های کپی نیست\nکیفیت: اصل", "original", None),
    ("برای خرید از ویتنام تماس بگیرید\nکیفیت: های کپی", "high_copy", None),
    ("کشور برند: آمریکا\nکیفیت: اصل", "original", None),
    ("کیفیت: های کپی، ارسال از ایران", "high_copy", None),
    ("کیفیت: اصل\nکشور سازنده چین نیست", "original", None),
    ("هایکپی\nرویه با ساختار مهندسی", "high_copy", None),
    ("کتونی اورجینال\nتولید و اتیکت آمریکا", "original", "US"),
    ("محصول کشور ویتنام (سفارش اروپا)", "unknown", "VN"),
])
def test_manual_seller_quality_contracts(text, category, country):
    result = extract_quality(text)
    assert result["category"] == category
    assert result["country"] == country


def setup_offer(session):
    now = datetime.now(timezone.utc)
    map_product(session, "ShoeStoreLinks", "quality-test", 40586)
    row = OfferInput(source="ShoeStoreLinks", external_id="quality-test", source_product_id="quality-test",
        retailer_id="redkicks", retailer="ردکیکس", market="iran", country="IR", currency="IRT",
        price="3000000", url="https://redkicks.ir/product/quality-test/", checked_at=now,
        snapshot=now, availability="in_stock", url_type="direct_product")
    result = refresh_offers(session, 40586, "ShoeStoreLinks", [row.model_dump(mode="json", exclude={"key", "price_amount"})])
    assert result["accepted"] == 1
    session.commit()
    return session.get(Offer, (40586, row.key))


def capture(offer, **overrides):
    return dict(shoe_id=offer.shoe_id, offer_key=offer.key, source_url=offer.payload["url"],
        captured_at=datetime.now(timezone.utc).isoformat(), product_text="کیفیت: های کپی ویتنام",
        identity_reviewed=True, **overrides)


def test_review_import_is_idempotent_preserves_history_and_feed_data(store):
    session = store[0]
    offer = setup_offer(session)
    original = dict(offer.payload)
    row = capture(offer)
    import_captures(session, [row, row])
    assert session.scalar(select(func.count()).select_from(OfferQualityEvidence)) == 1
    assert offer.payload == original
    result = present_quality(latest_evidence(session, [offer.key])[offer.key], offer.payload["url"])
    assert result.category == "high_copy" and result.country == "VN"
    row2 = dict(row, product_text="کیفیت: اصل", captured_at=(datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat())
    import_captures(session, [row2])
    assert session.scalar(select(func.count()).select_from(OfferQualityEvidence)) == 2
    assert present_quality(latest_evidence(session, [offer.key])[offer.key], offer.payload["url"]).category == "original"
    with pytest.raises(ValueError, match="conflicting_capture"):
        import_captures(session, [dict(row2, product_text="کیفیت: های کپی")])


@pytest.mark.parametrize("patch", [
    {"identity_reviewed": False}, {"source_url": "https://evil.example/x"},
    {"shoe_id": 1}, {"captured_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()},
])
def test_invalid_or_unreviewed_capture_rejected(store, patch):
    offer = setup_offer(store[0])
    with pytest.raises(ValueError):
        import_captures(store[0], [dict(capture(offer), **patch)])


def test_quality_no_carry_over_on_url_change_or_legacy_claim(store):
    session = store[0]
    offer = setup_offer(session)
    import_captures(session, [capture(offer)])
    row = latest_evidence(session, [offer.key])[offer.key]
    assert present_quality(row, "https://redkicks.ir/product/other/").category == "unknown"
    assert present_quality(None, offer.payload["url"]).category == "unknown"


def test_price_estimate_abstains_without_charging_and_bounds_model(store, monkeypatch):
    session = store[0]
    offer = setup_offer(session)
    shoe = session.get(Shoe, offer.shoe_id)
    calls = []
    def fake(schema, instructions, payload):
        calls.append(payload)
        return PriceProposal(category="unknown")
    monkeypatch.setattr("app.services.offer_quality.structured", fake)
    # Missing FX never calls provider.
    assert estimate_price_quality(session, offer, shoe).status == "insufficient_data"
    assert not calls
    now = datetime.now(timezone.utc)
    session.add(ExchangeRate(currency="USD", toman_per_unit=100000, source="test", source_url="https://www.tgju.org/profile/price_dollar_rl", source_time_label="test", fetched_at=now))
    session.commit()
    # FX alone and historical MSRP are insufficient; actual foreign observations are required.
    assert estimate_price_quality(session, offer, shoe).status == "insufficient_data"
    assert not calls
    monkeypatch.setattr("app.services.price_comparison.price_comparisons", lambda *a, **kw: {
        offer.key: dict(status="available", listing_price_toman=3000000, reference_median_toman=15000000)
    })
    result = estimate_price_quality(session, offer, shoe)
    assert result.status == "estimated" and result.category == "unknown" and len(calls) == 1
    assert "country" not in result.model_dump() and "confidence" not in result.model_dump()
    def broken(*args):
        raise RuntimeError("provider_unavailable")
    monkeypatch.setattr("app.services.offer_quality.structured", broken)
    assert estimate_price_quality(session, offer, shoe).status == "unavailable"
    from app.services.ai_runtime import AIQuotaExceeded
    def quota(*args):
        raise AIQuotaExceeded("quota")
    monkeypatch.setattr("app.services.offer_quality.structured", quota)
    with pytest.raises(AIQuotaExceeded):
        estimate_price_quality(session, offer, shoe)
    offer.checked_at = now - timedelta(days=2)
    monkeypatch.setattr("app.services.price_comparison.price_comparisons", lambda *a, **kw: {})
    assert estimate_price_quality(session, offer, shoe).status == "insufficient_data"
    assert len(calls) == 1


def test_price_declared_never_overwrites_and_failure_preserves_offer(store, monkeypatch):
    session = store[0]
    offer = setup_offer(session)
    shoe = session.get(Shoe, offer.shoe_id)
    import_captures(session, [capture(offer)])
    assert estimate_price_quality(session, offer, shoe).status == "insufficient_data"
    monkeypatch.setattr("app.services.price_comparison.price_comparisons", lambda *a, **kw: {
        offer.key: dict(status="available", listing_price_toman=3000000, reference_median_toman=15000000)
    })
    calls = []
    def fake(schema, instructions, payload):
        calls.append(payload)
        return PriceProposal(category="unknown")
    monkeypatch.setattr("app.services.offer_quality.structured", fake)
    assert estimate_price_quality(session, offer, shoe).status == "estimated"
    assert len(calls) == 1
    declared = present_quality(latest_evidence(session, [offer.key])[offer.key], offer.payload["url"])
    assert declared.category == "high_copy" and declared.country == "VN"
    assert offer.price == 3000000


def test_public_quality_read_and_wrong_listing_scope(client, store):
    offer = setup_offer(store[0])
    import_captures(store[0], [capture(offer)])
    store[0].commit()
    data = client.get("/api/shoes/adidas-adizero-evo-sl/offers?source=ShoeStoreLinks").json()
    result = next(item for item in data["items"] if item["key"] == offer.key)
    assert result["quality"]["category"] == "high_copy" and result["quality"]["country"] == "VN"
    response = client.post("/api/shoes/nike-pegasus-41/offers/" + offer.key + "/quality-estimate", json={})
    assert response.status_code == 404
    forbidden = client.post("/api/shoes/adidas-adizero-evo-sl/offers/" + offer.key + "/quality-estimate",
                            json={}, headers={"Origin": "https://untrusted.example"})
    assert forbidden.status_code == 403


def test_coverage_export_does_not_invent_inventory(store, tmp_path):
    setup_offer(store[0])
    report = export_queue(store[0], tmp_path)
    assert report["domestic_listings"] >= 1
    assert '"identity_reviewed": false' in (tmp_path / "quality-review.jsonl").read_text()


def test_scoped_page_parser_excludes_footer_related_and_scripts():
    from app.importers.quality_pages import ProductFacts
    parser = ProductFacts()
    parser.feed('''<h1>کفش نایک</h1><table class="shop_attributes"><tr><th>کیفیت:</th><td>های کپی ویتنام</td></tr></table>
      <footer>کیفیت: اصل</footer><section class="related"><h1>کفش اصل</h1></section>
      <script>کیفیت: اصل</script>''')
    assert extract_quality(parser.product_text)["category"] == "high_copy"
    assert "اصل" not in parser.product_text


def test_product_specific_authenticity_widget_not_general_icon():
    from app.importers.quality_pages import ProductFacts
    parser = ProductFacts()
    parser.feed('''<h1>Adistar 3</h1><div class="elementor-icon-box-content"><h3>ضمانت اصالت محصول</h3>
      <p>این محصول با تضمین اصالت عرضه می‌شود.</p></div>
      <footer><div class="elementor-icon-box-content"><h3>ضمانت اصالت محصول</h3><p>این محصول های کپی است</p></div></footer>''')
    assert extract_quality(parser.product_text)["category"] == "original"
    assert "های کپی" not in parser.product_text


def test_description_audit_reads_only_the_product_not_related_products_or_footer():
    from app.importers.quality_pages import ProductFacts
    html = '''<h1>اسیکس ژل نیمباس 25</h1>
    <div id="tab-description" class="woocommerce-Tabs-panel--description">
      <h2>کیفیت ساخت</h2><p>این کفش هایکپی درجه یک ویتنامی است.</p>
      <div class="related"><p>کیفیت: مستر کوالیتی</p></div>
    </div><footer>تمامی کفش‌ها اصل هستند؛ مستر کوالیتی هم داریم.</footer>'''
    parser = ProductFacts()
    parser.feed(html)
    result = extract_quality(parser.product_text)
    assert result['category'] == 'high_copy' and result['country'] == 'VN'
    assert 'مستر' not in parser.product_text
    assert any('هایکپی' in e for e in result['evidence'])


@pytest.mark.parametrize('statement,category,country', [
    ('نایک V2K مستر ویتنامی', 'master_quality', 'VN'),
    ('کیفیت: مستر چینی', 'master_quality', 'CN'),
    ('هایکپی درجه یک ویتنامی', 'high_copy', 'VN'),
    ('هایکپی؛ برند ویتنامی', 'high_copy', None),
    ('هایکپی برند چینی', 'high_copy', None),
    ('Lacoste Court Master Pro', 'unknown', None),
    ('مدل مستر؛ ارسال از چین', 'unknown', None),
    ('کیفیت: اصل؛ کیفیت: مستر کوالیتی', 'conflicting', None),
])
def test_replica_adjectives_are_seller_evidence_not_model_names(statement, category, country):
    result = extract_quality(statement)
    assert result['category'] == category and result['country'] == country


def test_bakala_product_attribute_rows_keep_country_and_quality_scoped():
    from app.importers.quality_pages import ProductFacts
    p = ProductFacts()
    p.feed('''<h1>Nike V2K Run</h1><ul class="bakala-product-specifications-list">
    <li><div><p>مشخصات کلی.کشور سازنده</p><p>ویتنام</p></div></li>
    <li><div><p>مشخصات کلی.کیفیت</p><p>مستر کوالیتی</p></div></li></ul>
    <div class="related"><ul class="bakala-product-specifications-list"><li>کیفیت: اصل</li></ul></div>''')
    q = extract_quality(p.product_text)
    assert q['category'] == 'master_quality' and q['country'] == 'VN'
    assert 'اصل' not in p.product_text
