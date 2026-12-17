from types import SimpleNamespace

from app.embeddings.documents import build_document
from app.schemas.search import Preferences
from app.services.buyer_reviews import summarize
from app.services.buying_health import buying_health
from app.services.recommendation_scoring import score_product


def test_unknown_preferences_are_not_known_mismatches():
    doc = build_document(SimpleNamespace(id=1,name='Example',brand='Example',summary={}), [])
    scores = score_product(doc, Preferences(weight='light'), {}, 0, False)
    assert scores['match_score'] is None
    assert scores['data_coverage'] == 0
    assert scores['ranking_score'] == 0


def test_human_rates_deduplicate_trials_and_keep_missing_unknown():
    results=[dict(case_id='a',trial=1,status='pass'),dict(case_id='b',trial=1,status='pass')]
    reviews=[dict(case_id='a',trial=1,scores=dict(verdict='accept',top3_relevant=True)),
             dict(case_id='a',trial=1,scores=dict(verdict='reject',top3_relevant=False)),
             dict(case_id='b',trial=1,scores=dict(verdict='needs_review',buyable=True))]
    s=summarize(reviews,results)
    assert s['reviewed_trials']==1 and s['coverage']==.5
    assert s['metrics']['top3_relevant']==dict(reviewed=1,success=0,rate=0,disagreements=1)
    assert s['metrics']['buyable']['rate'] is None


def test_stale_priority_alert_is_not_an_inventory_claim():
    s=buying_health([dict(id=1,name='A',score=90)],{1},set())
    assert s['status']=='critical' and s['priority_linked']==1 and s['priority_fresh']==0
    assert s['alerts'][0]['code']=='no_fresh_domestic_observations'
    assert buying_health([],set(),set())['priority_fresh_ratio'] is None


def test_match_score_change_preserves_conservative_rank_and_shows_observed_fit():
    from app.models.catalog import Measurement
    metrics=[Measurement(shoe_id=1,key='weight_g',value=200,unit='g',provenance={'origin':'lab_measured'})]
    doc=build_document(SimpleNamespace(id=1,name='Example',brand='Example',summary={}),metrics)
    s=score_product(doc,Preferences(weight='light',cushion='soft'),{},0,False)
    assert s['match_score']==100 and s['data_coverage']==.5
    assert s['ranking_score']==50  # Previous ranking lower bound is retained exactly.


def test_price_metadata_never_fabricates_calibration():
    from app.schemas.offer_quality import PriceCalibration
    from app.services.price_comparison import PRICE_POLICY
    assert PRICE_POLICY==PriceCalibration()
    assert PRICE_POLICY.status=='uncalibrated' and PRICE_POLICY.labeled_samples==0
