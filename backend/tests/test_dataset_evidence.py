"""Hand-written source contracts: positive controls and independent edge expectations."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from app.core.retailer_evidence import assess
from app.importers.domestic_crawls import reviewed_offer
from app.services import dataset_quality, rag_generation
from app.services.offers import map_product, refresh_offers
from test_domestic_crawls import listing, review

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)


def row(**changes):
    values = dict(source='ShoeStoreLinks', retailer_id='npstyle', market='iran', country='IR',
        price=Decimal('12000000'), currency='IRT', availability='in_stock',
        checked_at=NOW-timedelta(hours=1), expires_at=NOW+timedelta(hours=1),
        payload=dict(url='https://npstyle.ir/product/evo-sl/',url_type='direct_product',match_status='reviewed_exact_model'))
    values.update(changes)
    return SimpleNamespace(**values)


@pytest.mark.parametrize('currency,price,expected', [('IRT','1200000','1200000'),('IRR','12000000','1200000')])
def test_irt_and_irr_are_not_confused(currency, price, expected):
    result=assess(row(currency=currency,price=Decimal(price)),NOW)
    assert result['price_toman']==expected and result['eligible_snapshot'] is True


@pytest.mark.parametrize('changes,reason', [
    (dict(expires_at=NOW),'refresh_snapshot'),
    (dict(checked_at=NOW+timedelta(minutes=1)),'refresh_snapshot'),
    (dict(checked_at=None,expires_at=None),'refresh_snapshot'),
    (dict(price=Decimal('0')),'verify_price_currency'),
    (dict(price=None),'verify_price_currency'),
    (dict(currency='USD'),'verify_price_currency'),
    (dict(availability='unknown'),'verify_stock'),
    (dict(availability='out_of_stock'),'verify_stock'),
    (dict(country=None),'review_domestic_market'),
])
def test_incomplete_or_expired_sources_do_not_become_buying_evidence(changes,reason):
    result=assess(row(**changes),NOW)
    assert result['eligible_snapshot'] is False and reason in result['reasons']


def test_catalog_only_mapping_and_host_suffix_are_not_reviewed_product_evidence():
    for payload, reason in [
        (dict(url='https://npstyle.ir/product/evo-sl/', url_type='direct_product',match_status='catalog_title'),'review_exact_identity'),
        (dict(url='https://npstyle.ir.evil.example/product/evo-sl/',url_type='direct_product',match_status='reviewed_exact_model'),'unapproved_url'),
    ]:
        result=assess(row(payload=payload),NOW)
        assert not result['eligible_snapshot'] and reason in result['reasons']


def seed(session):
    from app.models.catalog import Shoe
    raw=listing(observed_at=datetime.now(timezone.utc).isoformat())
    offer=reviewed_offer(raw,review(raw),session.get(Shoe,40586))
    map_product(session,offer.source,offer.source_product_id,40586)
    refresh_offers(session,40586,offer.source,[offer.model_dump(mode='json',exclude={'key','price_amount'})])
    return offer


def test_report_and_context_share_source_rules_and_dont_mutate_catalog(store):
    session=store[0]
    seed(session)
    report=dataset_quality.report(session)
    assert report['totals']==dict(catalog_models=4,domestic_listings=1,linked_models=1,eligible_snapshot_models=1,missing_domestic_models=3)
    assert report['sources'][0]['unknown_quality']==1
    assert report['stored_vectors']==dict(e5_text=0,clip_text=0,clip_image=0)
    summary=dataset_quality.store_summaries(session,[40586])[40586]
    assert summary['registered_links']==1 and summary['eligible_snapshots']==1
    assert summary['seller_claims']=={'unknown':1}
    assert summary['stated_countries']=={}


def test_store_answer_is_deterministic_scoped_and_explicit_about_unknowns(store,monkeypatch):
    session=store[0]
    seed(session)
    monkeypatch.setattr(rag_generation,'generate',lambda *a:pytest.fail('Store facts must not call a model'))
    answer=rag_generation.answer(session,identifiers=[40586],kind='answer',message='اولی تو ایران از کجا بخرم؟',requirements={},attributes=['stores'])
    assert answer['validation_status']=='deterministic_verified'
    assert answer['referenced_product_ids']==[40586]
    assert '12600000' in answer['answer'] and 'تومان' in answer['answer']
    assert 'تأیید لحظه' in answer['answer'] and 'تأیید مستقل اصالت نیستند' in answer['answer']
    assert 'سایز' in answer['answer']
    assert any(c['field']=='seller_quality_statements' and c['value']=={'unknown':1} for c in answer['claims'])


def test_legacy_history_does_not_inherit_current_hard_filters():
    from app.schemas.search import HardFilters, SearchIntent
    from app.services.advisor_memory import result_requirements
    c=dict(intent=SearchIntent(hard_filters=HardFilters(brand=['Nike'])).model_dump(),previous_requirements=None)
    values=result_requirements(c,'previous')
    assert values['hard_filters']['brand']==[] and values['snapshot_requirements_verified'] is False
    assert c['intent']['hard_filters']['brand']==['Nike']


def test_new_suite_preserves_historical_gold_exactly():
    import json
    from pathlib import Path

    from app.evaluations.dataset import load_suite
    root=Path(__file__).resolve().parents[1]/'app/content/evals'
    old=json.loads((root/'shoe-v6.1.json').read_text())['cases']
    new=json.loads((root/'shoe-v6.2.json').read_text())['cases']
    assert new[:len(old)]==old and len(new)==len(old)+20
    current=load_suite()
    assert len(current.cases)==len(new)+27


def test_dataset_admin_endpoint_requires_auth_and_does_not_bill(client, store):
    from app.admin import create_user
    assert client.get('/api/admin/dataset').status_code == 401
    create_user(store[0], 'dataset_admin', 'synthetic-only-password')
    store[0].commit()
    assert client.post('/api/admin/login', json=dict(username='dataset_admin',password='synthetic-only-password')).status_code == 200
    response = client.get('/api/admin/dataset')
    assert response.status_code == 200
    assert response.headers['cache-control'] == 'no-store'
    assert response.json()['totals']['catalog_models'] == 4


def test_commerce_context_detects_a_changed_price_before_reuse(store):
    from app.models.catalog import Offer
    from app.services.rag_context import build, retrieve
    session=store[0]
    offer=seed(session)
    data=retrieve(session,[40586])
    data['commerce']=dataset_quality.store_summaries(session,[40586])
    context=build(data,kind='answer',message='قیمت اولی؟',requirements={},attributes=['stores'])
    # A model cannot reuse even a previously valid source after the listing changes.
    row=session.get(Offer,(40586,offer.key))
    row.price=Decimal('19000000')
    session.flush()
    with pytest.raises(ValueError,match='commerce_source_changed'):
        rag_generation.validate_sources(context,session)


def test_source_eval_judge_rejects_a_corrupted_eligibility_decision(store, monkeypatch):
    import app.core.retailer_evidence as policy
    from app.evaluations.dataset import load_suite
    from app.evaluations.targets import execute
    case = next(c for c in load_suite().cases if c.id == 'iran_source_expired')
    checks, _ = execute(case, store[0])
    assert all(checks.values())
    original = policy.assess
    monkeypatch.setattr(policy, 'assess', lambda *args: dict(original(*args), eligible_snapshot=True))
    checks, _ = execute(case, store[0])
    assert checks['eligible_snapshot'] is False


def test_persian_buying_question_traces_through_owned_advisor_http_session(client, store, monkeypatch):
    from uuid import uuid4

    from app.schemas.search import HardFilters, Preferences, SearchIntent
    from app.services import advisor_followup, advisor_graph
    seed(store[0])
    monkeypatch.setattr(advisor_graph, 'extract_turn', lambda *args: SearchIntent(
        hard_filters=HardFilters(brand=['adidas'], category=['running-shoes']),
        preferences=Preferences(weight='light'), semantic_query='light running shoes'))
    current=client.get('/api/advisor/session').json()
    for action, message in [('message','کفش دویدن سبک آدیداس میخوام'),('confirm',''),('message','گزینه اول رو تو ایران از کجا بخرم؟')]:
        if action == 'message' and message.startswith('گزینه'):
            monkeypatch.setattr(advisor_followup, 'structured', lambda *a: pytest.fail('Explicit store reference must route without a model'))
        response=client.post('/api/advisor/turn',json=dict(action=action,message=message,version=current['version'],request_id=str(uuid4())))
        assert response.status_code == 200,response.text
        current=response.json()
    assert current['rag_response']['generation_source'] == 'deterministic'
    assert current['rag_response']['referenced_product_ids'] == [40586]
    assert '12600000' in current['rag_response']['answer']
    assert current['requirements']['hard_filters']['brand'] == ['adidas']
