"""Manually specified listing evidence outcomes; never infer authenticity from price."""
from datetime import datetime, timedelta, timezone

import pytest
from app.importers.offer_quality import import_captures
from test_offer_quality import capture, setup_offer


def test_catalog_and_detail_expose_current_listing_claim_not_model_authentication(client, store):
    offer = setup_offer(store[0])
    import_captures(store[0], [capture(offer)])
    store[0].commit()
    card = next(x for x in client.get('/api/catalog').json()['items'] if x['shoe_id'] == offer.shoe_id)
    summary = card['quality_summary']
    assert summary['status'] == 'declared'
    assert summary['categories'] == [{'category': 'high_copy', 'listings': 1}]
    assert summary['authentication'] == 'unverified'
    detail = client.get('/api/shoes/adidas-adizero-evo-sl').json()
    assert detail['summary']['quality_summary'] == summary


def test_expired_evidence_is_not_a_current_quality_label(client, store):
    offer = setup_offer(store[0])
    row = capture(offer)
    row['captured_at'] = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
    import_captures(store[0], [row])
    store[0].commit()
    summary = client.get('/api/shoes/adidas-adizero-evo-sl').json()['summary']['quality_summary']
    assert summary['status'] == 'unknown'
    assert summary['categories'] == []
    assert summary['stale_listings'] == 1


def test_price_hypothesis_cannot_certify_any_replica_tier(store, monkeypatch):
    from app.models.catalog import Shoe
    from app.schemas.offer_quality import PriceProposal
    from app.services.offer_quality import estimate_price_quality

    offer = setup_offer(store[0])
    monkeypatch.setattr('app.services.price_comparison.price_comparisons', lambda *a, **k: {
        offer.key: dict(status='available', listing_price_toman=3000000, reference_median_toman=15000000)
    })
    monkeypatch.setattr('app.services.offer_quality.structured', lambda *a: PriceProposal(category='master_quality'))
    result = estimate_price_quality(store[0], offer, store[0].get(Shoe, offer.shoe_id))
    assert result.category == 'unknown'


def test_summary_uses_latest_capture_and_one_batched_query(store):
    from app.services.quality_summary import summaries
    from sqlalchemy import event

    session = store[0]
    offer = setup_offer(session)
    old = capture(offer)
    old['captured_at'] = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    import_captures(session, [old, capture(offer)])
    statements = []
    bind = session.get_bind()
    def observe(*args):
        statements.append(args[2])
    event.listen(bind, 'before_cursor_execute', observe)
    try:
        result = summaries(session, [40586, 40390, 41349, 32423])
    finally:
        event.remove(bind, 'before_cursor_execute', observe)
    assert len(statements) == 1
    assert result[40586]['categories'] == [{'category': 'high_copy', 'listings': 1}]
    assert result[40390]['categories'] == []


def test_new_unknown_clears_previous_claim_and_url_change_does_not_inherit(store):
    from app.services.quality_summary import summaries

    offer = setup_offer(store[0])
    row = capture(offer)
    row['captured_at'] = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    import_captures(store[0], [row])
    newer = capture(offer)
    newer['product_text'] = 'جنس رویه: مش'
    import_captures(store[0], [newer])
    result = summaries(store[0], [offer.shoe_id])[offer.shoe_id]
    assert result['status'] == 'unknown'
    assert result['unknown_listings'] == 1
    offer.payload = dict(offer.payload, url='https://redkicks.ir/product/new/')
    assert summaries(store[0], [offer.shoe_id])[offer.shoe_id]['categories'] == []


def test_quality_gold_preserves_old_cases_and_judge_rejects_wrong_authentication(monkeypatch):
    import json

    from app.evaluations.dataset import DATASET, load_suite
    from app.evaluations.targets import execute

    previous = json.loads(DATASET.with_name('shoe-v6.6.json').read_text())['cases']
    raw = json.loads(DATASET.read_text())['cases']
    assert raw[:len(previous)] == previous
    case = next(c for c in load_suite().cases if c.id == 'quality_evidence_original')
    monkeypatch.setattr('app.core.config.get_settings', lambda: type('Settings', (), {'ai_observability_enabled': False})())
    checks, actual = execute(case, None)
    assert all(checks.values())
    monkeypatch.setattr('app.evaluations.quality.evaluate', lambda *a: dict(actual, authentication='verified'))
    checks, _ = execute(case, None)
    assert checks['authentication'] is False


@pytest.mark.parametrize('path', ['/api/catalog', '/api/featured', '/api/shoes/adidas-adizero-evo-sl'])
def test_all_card_read_paths_explicitly_expose_unknown(client, path):
    data = client.get(path).json()
    cards = data['items'] if 'items' in data else [data['summary']]
    assert cards
    assert all(c['quality_summary']['authentication'] == 'unverified' for c in cards)


def test_price_signal_fallback_is_numeric_and_does_not_change_category(store, monkeypatch):
    from app.services.quality_summary import summaries
    offer = setup_offer(store[0])
    monkeypatch.setattr('app.services.price_comparison.price_comparisons', lambda *a, **k: {
        offer.key: dict(status='available', signal='far_below_reference')
    })
    result = summaries(store[0], [offer.shoe_id])[offer.shoe_id]
    assert result['price_signals'] == ['far_below_reference']
    assert result['categories'] == []
    assert result['authentication'] == 'unverified'
    import_captures(store[0], [capture(offer)])
    assert summaries(store[0], [offer.shoe_id])[offer.shoe_id]['price_signals'] == []


def test_insufficient_price_evidence_is_not_presented_as_a_quality_guess(store, monkeypatch):
    from app.services.quality_summary import summaries
    offer = setup_offer(store[0])
    monkeypatch.setattr('app.services.price_comparison.price_comparisons', lambda *a, **k: {
        offer.key: dict(status='insufficient_data', signal=None)
    })
    assert summaries(store[0], [offer.shoe_id])[offer.shoe_id]['price_signals'] == []
