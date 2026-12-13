from app.schemas.rag import FollowupDecision
from app.schemas.search import HardFilters, Preferences, SearchIntent
from app.services import advisor_followup, advisor_graph


def refine(intent, decision, message='نرم‌تر باشه'):
    c = advisor_graph.initial_state()
    c['intent'] = intent.model_dump()
    c['followup'] = decision.model_dump()
    return SearchIntent.model_validate(advisor_graph.refine_search(
        {'conversation': c, 'request': {'message': message}},
        {'configurable': {'session': None}})['conversation']['intent'])


def initial():
    return SearchIntent(hard_filters=HardFilters(category=['walking-shoes'], weight_max=250, drop_max=10),
                        semantic_query='walking shoes, preferably Nike, affordable and minimalist appearance')


def test_real_refinement_retains_unrelated_wishes_and_numeric_limits():
    result = refine(initial(), FollowupDecision(kind='refine', delta=SearchIntent(
        semantic_query='softer foam', preferences=Preferences(cushion='soft'))))
    assert all(v in result.semantic_query for v in ['Nike', 'affordable', 'minimalist'])
    assert result.hard_filters.weight_max == 250 and result.hard_filters.drop_max == 10
    assert result.hard_filters.brand == []
    assert result.preferences.cushion == 'soft'


def test_removal_then_repeated_refinements_never_restore_brand_or_old_style():
    decision = advisor_followup.route('Remove brand preference', {'intent': initial().model_dump()}, ())
    result = refine(initial(), decision)
    assert 'Nike' not in result.semantic_query
    for _ in range(25):
        result = refine(result, FollowupDecision(kind='refine', delta=SearchIntent(semantic_query='chunky appearance')))
    assert 'minimalist' not in result.semantic_query and 'Nike' not in result.semantic_query
    assert 'affordable' in result.semantic_query and 'chunky' in result.semantic_query
    assert len(result.semantic_query) < 1800


def test_mandatory_brand_and_old_state_are_distinct():
    old = initial()
    old.hard_filters.brand = ['Nike']
    result = refine(old, FollowupDecision(kind='refine', delta=SearchIntent(semantic_query='chunky appearance')))
    assert result.hard_filters.brand == ['Nike']
    assert result.semantic_preferences.appearance == 'chunky appearance'


def test_similar_lighter_and_shopping_receive_preserved_wishes(monkeypatch):
    from types import SimpleNamespace

    from app.services import advisor_shopping, rag_context, recommendations
    c = advisor_graph.initial_state(guided=True)
    c['intent'] = initial().model_dump()
    c['current_products'] = [{'product_id': 10, 'name': 'Synthetic Shoe', 'slug': 'synthetic-shoe'}]
    c['followup'] = FollowupDecision(kind='similar', positions=[1], delta=SearchIntent(
        semantic_query='lighter shoes', preferences=Preferences(weight='light'))).model_dump()
    doc = SimpleNamespace(name='Synthetic Shoe', facts={'measurements': {
        'weight_g': {'value': 240, 'unit': 'g', 'provenance': {'origin': 'lab_measured'}}}})
    monkeypatch.setattr(rag_context, 'retrieve', lambda *args, **kwargs: {'docs': {10: doc}})
    state = advisor_graph.refine_search({'conversation': c, 'request': {'message': 'مثل اول ولی سبک‌تر'}},
                                       {'configurable': {'session': None}})['conversation']
    assert state['similarity_anchor'] == 10
    assert state['intent']['hard_filters']['weight_max'] == 240
    assert state['intent']['hard_filters']['weight_max_exclusive'] is True
    assert all(v in state['intent']['semantic_query'] for v in ['Nike', 'affordable', 'minimalist'])
    state.pop('similarity_anchor')  # Retrieval anchor was checked above; isolate downstream propagation.
    state['phase'] = 'review'
    received = {}
    def search(session, request, encoder, **kwargs):
        received['query'] = request.q
        received['intent'] = kwargs['validated_intent']
        return {'items': [], 'status': 'ok'}
    def annotate(session, result, query):
        received['shopping'] = query
        return result
    monkeypatch.setattr(recommendations, 'search', search)
    monkeypatch.setattr(advisor_shopping, 'annotate', annotate)
    advisor_graph.recommend({'conversation': state}, {'configurable': {'session': None}})
    assert all(v in received['query'] and v in received['shopping'] for v in ['Nike','affordable','minimalist'])
    assert received['intent'].hard_filters.weight_max == 240


def test_removing_numeric_limit_does_not_restore_it_from_mandatory_brand_text():
    old = SearchIntent(hard_filters=HardFilters(brand=['Nike'], weight_max=250),
                       semantic_query='Nike running shoes at most 250 grams; affordable; minimalist appearance')
    result = refine(old, FollowupDecision(kind='refine', clear_hard=['weight_max']))
    assert result.hard_filters.brand == ['Nike'] and result.hard_filters.weight_max is None
    assert '250' not in result.semantic_query
    assert 'affordable' in result.semantic_query and 'minimalist' in result.semantic_query


def test_removal_clears_only_related_evidence():
    old = initial()
    old.evidence = {'hard_filters.weight_max': 'حداکثر 250 گرم', 'hard_filters.drop_max': 'حداکثر 10 میلیمتر'}
    result = advisor_followup.patch(old, FollowupDecision(kind='refine', clear_hard=['weight_max']))
    assert 'hard_filters.weight_max' not in result.evidence
    assert result.evidence['hard_filters.drop_max'] == 'حداکثر 10 میلیمتر'
