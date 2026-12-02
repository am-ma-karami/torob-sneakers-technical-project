"""Meaning-preserving spelling/usage controls; mocked models, no paid calls."""
from uuid import uuid4

import pytest
from app.schemas.search import SearchIntent
from app.services import advisor_intent
from app.services.search_intent import validate_intent


@pytest.mark.parametrize('quote', [
    'بتونم روزانه بپوشم', 'هر روز بپوشم', 'روزانه استفاده کنم',
    'هرروز استفاده کنم', 'روزانه می\u200cپوشم', 'daily wear', 'everyday shoes',
])
def test_daily_clothing_usage_is_valid_without_invented_measurements(quote):
    value = validate_intent({'preferences': {'usage': 'all-day wear'},
        'semantic_query': 'Versatile everyday shoes', 'evidence': {'preferences.usage': quote}}, quote, [])
    assert value.preferences.usage == 'all-day wear'
    assert not value.hard_filters.active()


@pytest.mark.parametrize('quote', ['روزانه دویدن', 'daily road running', 'هر روز برای تمرین', 'روزمره نمیخوام', 'روزانه استفاده نمی‌کنم', 'روزانه نمی‌پوشم'])
def test_daily_frequency_or_negative_casual_is_not_daily_clothing(quote):
    with pytest.raises(ValueError):
        validate_intent({'preferences': {'usage': 'all-day wear'},
            'semantic_query': 'shoes', 'evidence': {'preferences.usage': quote}}, quote, [])


@pytest.mark.parametrize('quote,key,value', [('كفش سبك', 'weight', 'light'),
    ('فضاي جلوي پا جادار', 'width', 'wide'), ('برای کوه', 'usage', 'hiking')])
def test_equivalent_script_and_activity_words_are_valid_evidence(quote, key, value):
    parsed = validate_intent({'preferences': {key: value}, 'semantic_query': 'shoes',
        'evidence': {'preferences.'+key: quote}}, quote, [])
    assert getattr(parsed.preferences, key) == value


def test_invalid_model_interpretation_is_not_reported_as_provider_outage(client, monkeypatch):
    monkeypatch.setattr(advisor_intent, 'structured', lambda *args: SearchIntent.model_validate({
        'hard_filters': {'weight_max': 250}, 'semantic_query': 'shoes',
        'evidence': {'hard_filters.weight_max': 'وزن حداکثر 250 گرم'}}))
    initial = client.get('/api/advisor/session').json()
    accepted = client.post('/api/advisor/turn',json={'version':initial['version'],
        'request_id':str(uuid4()), 'message':'وزن حداکثر 250 گرم'})
    assert accepted.status_code == 200
    monkeypatch.setattr(advisor_intent, 'structured', lambda *args: SearchIntent.model_validate({
        'hard_filters': {'weight_max': 999}, 'semantic_query': 'shoes',
        'evidence': {'hard_filters.weight_max': 'وزن حداکثر 250 گرم'}}))
    original = client.get('/api/advisor/session').json()
    r = client.post('/api/advisor/turn', json={'version':original['version'],
        'request_id':str(uuid4()), 'message':'وزن حداکثر 250 گرم'})
    assert r.status_code == 422
    assert 'در دسترس' not in r.json()['error']['message']
    state = client.get('/api/advisor/session').json()
    assert state['version'] == original['version']
    assert state['requirements'] == original['requirements']


def test_actual_provider_error_keeps_service_unavailable_status(client, monkeypatch):
    def unavailable(*args):
        raise RuntimeError('synthetic provider failure')
    monkeypatch.setattr(advisor_intent,'structured',unavailable)
    s = client.get('/api/advisor/session').json()
    r = client.post('/api/advisor/turn',json={'version':s['version'],'request_id':str(uuid4()),'message':'کفش روزمره'})
    assert r.status_code == 503
