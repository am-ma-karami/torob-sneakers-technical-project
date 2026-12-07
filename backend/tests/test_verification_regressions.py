"""Reproductions discovered by real-vector/provider/browser verification."""

import pytest
from app.schemas.search import SearchIntent
from app.services.search_intent import validate_intent


def test_literal_inverse_weight_quote_is_a_supported_light_preference():
    value = dict(
        hard_filters={"category": ["running-shoes"]},
        preferences={"weight": "light"},
        semantic_query="Running shoes that are not too heavy.",
        evidence={"hard_filters.category": "کفش واسه دویدن میخوام", "preferences.weight": "وزنش زیاد نباشه"},
    )
    actual = validate_intent(value, "کفش واسه دویدن میخوام، وزنش زیاد نباشه", ["Nike"])
    assert actual.preferences.weight == "light" and actual.hard_filters.weight_max is None


@pytest.mark.parametrize("query", ["ارتفاعش زیاد نباشه", "عرضش زیاد نباشه", "وزنش کم نباشه"])
def test_unrelated_or_inverse_opposite_is_not_a_light_weight_preference(query):
    with pytest.raises(ValueError):
        validate_intent(
            dict(
                preferences={"weight": "light"},
                semantic_query="shoes",
                evidence={"preferences.weight": query},
            ),
            query,
            [],
        )


def test_hiking_usage_is_only_a_grounded_redundant_alternative():
    from app.evaluations.dataset import load_suite
    from app.evaluations.grading import intent_checks

    case = next(c for c in load_suite().cases if c.id == "intent_hiking_size")
    value = SearchIntent(
        hard_filters={"category": ["hiking-shoes"]}, preferences={"usage": "hiking"}, semantic_query="hiking"
    ).model_dump()
    value["purchase_requirements"] = [{"kind": "size", "quote": "سایز ۴۲", "verified": False}]
    assert intent_checks(value, case.expected)["preferences_exact"]
    value["preferences"]["usage"] = "walking"
    assert not intent_checks(value, case.expected)["preferences_exact"]


def test_url_options_survive_connection_timeout_configuration():
    from app.db.session import connection_options
    from sqlalchemy.engine import make_url

    url = make_url("postgresql+psycopg://test:synthetic@localhost/rad").update_query_dict(
        {"options": "-c search_path=rad_test_example,public"}
    )
    options = connection_options(url)
    assert "-c search_path=rad_test_example,public" in options
    assert options.endswith("-c statement_timeout=10000")


def test_short_literal_daily_quote_is_expanded_to_the_actual_running_span():
    value=dict(preferences={'usage':'jogging'},semantic_query='daily running',evidence={'preferences.usage':'روزانه'})
    result=validate_intent(value,'برای دویدن روزانه روی آسفالت فوم نرم میخوام',[])
    assert result.preferences.usage=='jogging'
    assert result.evidence['preferences.usage']=='دویدن روزانه'


@pytest.mark.parametrize('query',['برای پیاده روی روزانه میخوام','روزانه بپوشم','دویدن روزانه نمیخوام'])
def test_daily_alone_or_negated_running_cannot_create_jogging(query):
    with pytest.raises(ValueError):
        validate_intent(dict(preferences={'usage':'jogging'},semantic_query='shoes',evidence={'preferences.usage':'روزانه'}),query,[])


def test_real_driver_retains_schema_and_timeout_together(store):
    from app.core.config import get_settings
    from app.db.session import connection_options
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    schema = store[0].scalar(text('SELECT current_schema()'))
    url = make_url(get_settings().database_url).update_query_dict({'options': f'-c search_path={schema},public'})
    engine = create_engine(url, connect_args={'options': connection_options(url)})
    try:
        with engine.connect() as connection:
            assert connection.scalar(text('SELECT current_schema()')) == schema
            assert connection.scalar(text('SELECT count(*) FROM shoes')) == 4
            assert connection.scalar(text('SHOW statement_timeout')) == '10s'
    finally:
        engine.dispose()


def test_telemetry_connection_preserves_isolation_and_short_deadlines(store):
    from app.core.config import get_settings
    from app.services.observability import telemetry_connection_options
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url

    schema = store[0].scalar(text('SELECT current_schema()'))
    url = make_url(get_settings().database_url).update_query_dict({'options': f'-c search_path={schema},public'})
    # Use exactly the independent telemetry pool's connection options.
    options = telemetry_connection_options(url)
    telemetry = create_engine(url, connect_args={'connect_timeout': 2, 'options': options})
    try:
        with telemetry.connect() as connection:
            assert connection.scalar(text('SELECT current_schema()')) == schema
            assert connection.scalar(text('SELECT count(*) FROM shoes')) == 4
            assert connection.scalar(text('SHOW statement_timeout')) == '750ms'
            assert connection.scalar(text('SHOW lock_timeout')) == '200ms'
    finally:
        telemetry.dispose()


def test_provider_cannot_promote_a_literal_preferred_brand_to_a_hard_filter():
    actual = validate_intent(dict(
        hard_filters={'category': ['running-shoes'], 'brand': ['adidas']},
        semantic_query='Running shoes, preferably adidas',
        evidence={'hard_filters.category': 'کفش دویدن', 'hard_filters.brand': 'ترجیحا ادیداس'},
    ), 'کفش دویدن میخوام ترجیحا ادیداس', ['adidas'])
    assert actual.hard_filters.brand == []
    assert 'adidas' in actual.semantic_query


@pytest.mark.parametrize('quote', ['فقط ادیداس', 'حتما ادیداس', 'ترجیحا فقط ادیداس'])
def test_mandatory_brand_is_never_demoted(quote):
    actual = validate_intent(dict(hard_filters={'brand': ['adidas']}, semantic_query='adidas',
        evidence={'hard_filters.brand': quote}), quote, ['adidas'])
    assert actual.hard_filters.brand == ['adidas']


@pytest.mark.parametrize('query', [
    'حتما ادیداس میخوام، ترجیحا ادیداس',
    'only adidas, preferably adidas',
    'adidas is required, preferably adidas',
])
def test_preferred_quote_cannot_erase_another_mandatory_brand_clause(query):
    quote = 'ترجیحا ادیداس' if 'ترجیحا' in query else 'preferably adidas'
    actual = validate_intent(dict(hard_filters={'brand': ['adidas']}, semantic_query='adidas',
        evidence={'hard_filters.brand': quote}), query, ['adidas'])
    assert actual.hard_filters.brand == ['adidas']


@pytest.mark.parametrize('clause,removed', [
    ('Should match any style', True),
    ('Should match any style and cost under 100 dollars', False),
    ('Should cure foot pain', False),
])
def test_style_semantics_do_not_discard_real_unsupported_requirements(clause, removed):
    actual = validate_intent(dict(semantic_query='Daily shoes that match any style',
        unsupported_requirements=[clause]), 'یه کفش میخوام به هر استایلی بیاد', [])
    assert (not actual.unsupported_requirements) == removed


def test_style_requirement_without_literal_user_evidence_is_not_removed():
    actual = validate_intent(dict(semantic_query='shoes that match any style',
        unsupported_requirements=['Should match any style']), 'کفش میخوام', [])
    assert actual.unsupported_requirements == ['Should match any style']
