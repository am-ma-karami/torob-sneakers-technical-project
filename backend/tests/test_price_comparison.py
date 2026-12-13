"""Fixed observations: no network, database, provider or generated gold."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.services.price_comparison import compare_prices

NOW = datetime(2026, 12, 5, tzinfo=timezone.utc)


def offer(price=100, currency="USD", market="foreign", retailer="a", shoe=1, **kw):
    values = dict(
        shoe_id=shoe,
        price=Decimal(price),
        currency=currency,
        market=market,
        retailer_id=retailer,
        variant_key=None,
        checked_at=NOW - timedelta(hours=1),
        expires_at=NOW + timedelta(hours=1),
        availability="in_stock",
        payload={"url_type": "direct_product", "match_status": "reviewed_exact_model"},
    )
    values.update(kw)
    return SimpleNamespace(**values)


def converter(price, currency, *args):
    return dict(price_toman=int(price * (100000 if currency == "USD" else 1)), conversion={"stale": False})


def test_foreign_median_uses_distinct_retailers_and_actual_observed_prices():
    refs = [
        offer(100, retailer="a"),
        offer(120, retailer="b"),
        offer(110, retailer="c"),
        offer(90, retailer="a"),
    ]
    result = compare_prices(offer(2000000, "IRT", "iran"), refs, {}, NOW, convert=converter)
    assert result["status"] == "available"
    assert result["retailers"] == 3 and result["reference_median_toman"] == 11000000
    assert result["signal"] == "far_below_reference"
    assert result["quality_category"] == "unknown" and result["country"] is None
    assert "MSRP" not in result["basis"]


def test_stale_future_wrong_model_and_variant_are_not_comparable():
    refs = [
        offer(100, retailer="a", checked_at=NOW + timedelta(seconds=1)),
        offer(110, retailer="b", shoe=2),
        offer(120, retailer="c", expires_at=NOW),
        offer(130, retailer="d", variant_key="other"),
    ]
    result = compare_prices(
        offer(2000000, "IRT", "iran", variant_key="red"), refs, {}, NOW, convert=converter
    )
    assert result["status"] == "insufficient_data"
    assert result["quality_category"] == "unknown"


def test_old_msrp_and_missing_fx_never_create_a_price_hypothesis():
    def missing(*a):
        return dict(price_toman=None, conversion=None)

    result = compare_prices(
        offer(2000000, "IRT", "iran"), [offer(100, retailer=x) for x in "abc"], {}, NOW, convert=missing
    )
    assert result["status"] == "insufficient_data"


def test_price_agreement_does_not_certify_authenticity_or_manufacturing_country():
    result = compare_prices(
        offer(11000000, "IRT", "iran"),
        [offer(100, retailer="a"), offer(110, retailer="b"), offer(120, retailer="c")],
        {},
        NOW,
        convert=converter,
    )
    assert result["signal"] == "within_reference_range"
    assert result["quality_category"] == "unknown" and result["country"] is None


def test_budget_order_preserves_all_candidates_and_actual_match_scores():
    from copy import deepcopy

    from app.services.advisor_shopping import order_budget_candidates

    cards = [
        dict(product_id=1, match_score=90),
        dict(product_id=2, match_score=80),
        dict(product_id=3, match_score=60),
        dict(product_id=4, match_score=None),
    ]
    original = deepcopy(cards)
    prices = {
        1: dict(minimum_toman="200"),
        2: dict(minimum_toman="100"),
        3: dict(minimum_toman="150"),
        4: dict(minimum_toman=None),
    }
    actual = order_budget_candidates(cards, prices)
    assert [x["product_id"] for x in actual] == [2, 1, 3, 4]
    assert cards == original
    assert sorted(x["product_id"] for x in actual) == [1, 2, 3, 4]


def test_ai_estimator_receives_observed_median_and_never_catalog_msrp(monkeypatch):
    from app.services import offer_quality

    monkeypatch.setattr(offer_quality, "rates_from_session", lambda *a: {})
    calls = []
    monkeypatch.setattr(
        "app.services.price_comparison.price_comparisons",
        lambda *a, **kw: {
            "k": dict(status="available", listing_price_toman=2000000, reference_median_toman=11000000)
        },
    )

    def propose(schema, prompt, payload):
        calls.append(payload)
        raise AssertionError("price-only provider call")

    monkeypatch.setattr("app.services.llm.structured", propose)
    row = offer(2000000, "IRT", "iran")
    row.key = "k"
    row.payload["url"] = "https://example.test/synthetic"
    result = offer_quality.estimate_price_quality(None, row, SimpleNamespace(price_usd=999999))
    assert result.status == "estimated" and len(calls) == 0
    assert result.inputs["reference_median_toman"] == 11000000
    assert "reference_msrp_usd" not in result.inputs
    assert result.model is None and result.basis == "observed_price_context_v1"


def test_two_retailer_ids_on_same_store_domain_are_one_price_source():
    refs = [offer(100, retailer="feed-a"), offer(110, retailer="feed-b"), offer(120, retailer="other")]
    for row, url in zip(
        refs,
        ["https://www.nike.com/product/a", "https://nike.com/product/b", "https://other.example/product/c"],
        strict=True,
    ):
        row.payload["url"] = url
    result = compare_prices(offer(2000000, "IRT", "iran"), refs, {}, NOW, convert=converter)
    assert result["status"] == "insufficient_data"
    assert result["retailers"] == 2


def test_known_different_style_codes_do_not_establish_a_comparable_reference():
    target = offer(2000000, "IRT", "iran")
    target.payload["manufacturer_sku"] = "DV1237-001"
    refs = [offer(100, retailer=x) for x in "abc"]
    for row in refs:
        row.payload["manufacturer_sku"] = "DV1238-001"
    result = compare_prices(target, refs, {}, NOW, convert=converter)
    assert result["status"] == "insufficient_data"


def test_large_price_gap_has_a_separate_possible_replica_hypothesis_not_a_quality_tier():
    result = compare_prices(offer(2000000, 'IRT', 'iran'), [offer(100, retailer=x) for x in 'abc'], {}, NOW, convert=converter)
    hypothesis = result.get('quality_hypothesis')
    assert hypothesis and hypothesis['category'] == 'possible_replica'
    assert 'احتمال' in hypothesis['label']
    assert hypothesis['confidence'] == 'uncalibrated'
    assert result['quality_category'] == 'unknown' and result['country'] is None
    assert 'مستر' in hypothesis['message'] and 'های' in hypothesis['message']


def test_price_hypothesis_abstains_for_agreement_stale_reference_or_missing_fx():
    refs = [offer(100, retailer=x) for x in 'abc']
    for target, sources, convert in [
        (offer(10000000, 'IRT', 'iran'), refs, converter),
        (offer(20000000, 'IRT', 'iran'), refs, converter),
        (offer(2000000, 'IRT', 'iran'), refs[:2], converter),
        (offer(2000000, 'IRT', 'iran'), [offer(100, retailer=x, expires_at=NOW) for x in 'abc'], converter),
        (offer(2000000, 'IRT', 'iran'), refs, lambda *a: dict(price_toman=None, conversion=None)),
    ]:
        result = compare_prices(target, sources, {}, NOW, convert=convert)
        assert result.get('quality_hypothesis') is None
