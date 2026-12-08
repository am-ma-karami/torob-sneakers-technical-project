"""Failures from the full real-model release evaluation, with unchanged gold."""
import pytest
from app.schemas.search import SearchIntent
from app.services import advisor_intent, search_intent


def test_translated_brand_quote_is_repaired_only_from_literal_user_alias():
    value = dict(hard_filters={'brand':['adidas'],'category':['running-shoes']},
                 semantic_query='adidas running shoes',
                 evidence={'hard_filters.brand':'adidas','hard_filters.category':'برای دویدن'})
    actual=search_intent.validate_intent(value,'برای دویدن فقط آدیداس میخوام',['adidas'])
    assert actual.hard_filters.brand==['adidas']
    assert actual.evidence['hard_filters.brand']=='آدیداس'


@pytest.mark.parametrize('message',['فقط نایکی میخوام','آدیداس نمیخوام','نایکی میخوام، آدیداس نباشه'])
def test_brand_quote_repair_never_invents_or_unnegates_brand(message):
    with pytest.raises(ValueError):
        search_intent.validate_intent(dict(hard_filters={'brand':['adidas']},semantic_query='adidas',
            evidence={'hard_filters.brand':'adidas'}),message,['adidas','Nike'])


def test_vague_mountain_use_does_not_duplicate_category_as_soft_ranking(monkeypatch):
    proposed=SearchIntent(hard_filters={'category':['hiking-shoes']},preferences={'usage':'hiking'},
        semantic_query='hiking shoe size 42',evidence={'hard_filters.category':'برای کوه','preferences.usage':'کوه'})
    monkeypatch.setattr(advisor_intent,'structured',lambda *a:proposed)
    actual=advisor_intent.extract_turn('برای کوه کفش سایز ۴۲ میخوام',{},None,[])
    assert actual.hard_filters.category==['hiking-shoes'] and actual.preferences.usage is None
    assert 'preferences.usage' not in actual.evidence


def test_generation_has_separate_bounded_timeout_without_extra_retries(monkeypatch):
    from contextlib import contextmanager
    from types import SimpleNamespace

    from app.schemas.rag import GroundedDraft
    from app.services import llm
    from pydantic import SecretStr
    settings=llm.get_settings()
    monkeypatch.setattr(settings,'metis_api_key',SecretStr('synthetic-release-test-key'))
    captured=[]
    @contextmanager
    def no_provider(*args):
        yield {}
    def model(**options):
        captured.append(options)
        def output(schema,**kwargs):
            value=GroundedDraft(response_type='answer', claims=[dict(evidence_id='sample',product_ids=[1],field='weight_g',value=223,unit='g',text='223 g')]) if schema is GroundedDraft else SearchIntent(semantic_query='shoe')
            return SimpleNamespace(invoke=lambda messages:value)
        return SimpleNamespace(with_structured_output=output)
    monkeypatch.setattr(llm,'provider_call',no_provider)
    monkeypatch.setattr(llm,'ChatOpenAI',model)
    llm.structured(GroundedDraft,'Use verified facts only.',{'q':'shoe'})
    llm.structured(SearchIntent,'Extract requirements.',{'q':'shoe'})
    assert captured[0]['timeout']==30 and captured[1]['timeout']==15
    assert all(v['max_retries']==0 for v in captured)
