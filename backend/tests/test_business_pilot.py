from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from app.importers.partner_feed import PartnerRow, ingest
from app.models.admin import ProductOutcome
from app.models.catalog import Offer
from app.repositories.product_metrics import summary
from app.services.offers import present_offer
from app.services.product_metrics import record
from fastapi import Response
from pydantic import ValidationError
from sqlalchemy import func, select
from starlette.requests import Request


def row(**extra):
    values=dict(shoe_id=40586,shoe_name='adidas Adizero EVO SL',brand='adidas',retailer_id='redkicks',
                retailer='Redkicks',url='https://redkicks.ir/product/business-test/',
                product_title='adidas Adizero EVO SL',price_toman=3000000,
                checked_at=datetime.now(timezone.utc),availability='in_stock')
    return PartnerRow(**dict(values,**extra))


def test_partner_feed_is_idempotent_and_preserves_no_inventory_as_unknown(store):
    s=store[0]
    result=ingest(s,[row(shipping_cost_toman=0,shipping_scope='nationwide')])
    assert result['processed']==1 and not result['missing_rows_retired']
    offer=s.scalars(select(Offer).where(Offer.payload['url'].astext=='https://redkicks.ir/product/business-test/')).one()
    first=offer.key
    assert present_offer(offer)['total_price_toman']==3000000
    ingest(s,[row()])
    assert s.scalar(select(func.count()).select_from(Offer).where(Offer.key==first))==1


def test_partner_feed_rejects_spoofing_and_payment_fields(store):
    with pytest.raises(ValueError):
        ingest(store[0],[row(shoe_name='Nike Pegasus 41')])
    with pytest.raises(ValueError):
        ingest(store[0],[row(url='https://evil.example.com/product')])
    with pytest.raises(ValueError):
        ingest(store[0],[row(product_title='Nike Pegasus 41')])
    with pytest.raises(ValidationError):
        row(sponsored=True)


def test_shipping_unknown_or_old_never_becomes_free_or_final_price():
    now=datetime.now(timezone.utc)
    payload=dict(source='RunRepeat',external_id='business',source_product_id='business',retailer_id='581',retailer='adidas',
                 url='https://www.adidas.de/product/ABC123.html',market='foreign',country='DE',currency='IRT',price=3000000)
    # Pure response fixture uses a domestic source currency; bypass importer only for presentation.
    payload.update(market='iran',country='IR')
    offer=SimpleNamespace(payload=payload,checked_at=now,expires_at=now+timedelta(hours=1),availability='in_stock',price=3000000,currency='IRT',source='RunRepeat',retailer_id='581',market='iran')
    assert present_offer(offer,now)['total_price_toman'] is None
    payload.update(shipping_cost_toman=200000,shipping_scope='nationwide',shipping_checked_at=(now-timedelta(days=2)).isoformat())
    assert present_offer(offer,now)['total_price_toman'] is None
    payload['shipping_checked_at']=now.isoformat()
    assert present_offer(offer,now)['total_price_toman']==3200000


def request(headers=()):
    return Request({'type':'http','method':'POST','scheme':'http','path':'/api/search','headers':headers,'server':('test',80)})


def test_outcome_events_deduplicate_and_respect_optout(store):
    s=store[0]
    record(s,request(),Response(),[],kind='search',operation='synthetic-business-test')
    record(s,request(),Response(),[],kind='search',operation='synthetic-business-test')
    assert s.scalar(select(func.count()).select_from(ProductOutcome))==1
    record(s,request([(b'dnt',b'1')]),Response(),[],kind='search')
    assert s.scalar(select(func.count()).select_from(ProductOutcome))==1
    result=summary(s)
    assert result['channels'][0]['final_responses']==1
    assert result['channels'][0]['empty_responses']==1
    assert result['channels'][0]['buyable_response_rate']==0


def test_no_product_events_means_unknown_not_zero(store):
    assert summary(store[0])['channels']==[]


def test_feedback_cannot_mutate_inventory_and_replaces_daily_helpfulness_vote(client,store):
    s=store[0]
    from app.models.admin import ProductFeedback
    assert client.post('/api/analytics/product-feedback',json=dict(category='helpful')).status_code==202
    assert client.post('/api/analytics/product-feedback',json=dict(category='not_helpful')).status_code==202
    assert s.scalar(select(func.count()).select_from(ProductFeedback))==1
    assert summary(s)['helpful_rate']==0
    assert client.post('/api/analytics/product-feedback',json=dict(category='price_wrong')).status_code==422
    assert client.post('/api/analytics/product-feedback',json=dict(category='price_wrong',shoe_id=40586,offer_key='a'*64)).status_code==404
    assert client.post('/api/analytics/product-feedback',json=dict(category='helpful'),headers={'Origin':'https://evil.example'}).status_code==403


def test_feedback_optout_is_reported_as_not_recorded(client,store):
    from app.models.admin import ProductFeedback
    r=client.post('/api/analytics/product-feedback',json=dict(category='helpful'),headers={'DNT':'1'})
    assert r.status_code==202 and r.json()['recorded'] is False
    assert store[0].scalar(select(func.count()).select_from(ProductFeedback))==0


def test_seller_quality_filter_is_source_evidence_not_a_price_guess(store):
    from app.repositories.offers import list_offers
    from app.schemas.offers import OffersQuery
    s=store[0]
    ingest(s,[row(seller_quality_statement='کیفیت محصول مستر کوالیتی ساخت ویتنام')])
    result=list_offers(s,40586,OffersQuery(source='ShoeStoreLinks',seller_quality='master_quality'))
    assert result['total']==1 and result['items'][0]['quality']['category']=='master_quality'
    assert list_offers(s,40586,OffersQuery(source='ShoeStoreLinks',seller_quality='original'))['total']==0
