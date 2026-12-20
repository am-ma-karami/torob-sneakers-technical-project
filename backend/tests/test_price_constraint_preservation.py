"""Literal monetary limits must survive incomplete provider proposals."""

import pytest
from app.services.intent_evidence import literal, price_only_requirement
from app.services.search_intent import validate_intent


@pytest.mark.parametrize('message, span', [
    ('فقط کفش با قیمت زیر 5 میلیون تومان میخوام', 'قیمت زیر 5 میلیون تومان'),
    ('قیمت کفش حداکثر ۵ میلیون تومان باشه', 'حداکثر 5 میلیون تومان'),
    ('برای پیاده‌روی کفش زیر ۵میلیون تومن میخوام', 'زیر 5میلیون تومن'),
    ('Shoes costing under 100 dollars only', 'under 100 dollars'),
    ('My budget is at most 5 million toman', 'at most 5 million toman'),
])
def test_omitted_monetary_limit_is_preserved_as_unsupported(message, span):
    intent=validate_intent({'semantic_query':'Footwear matching the stated budget'},message,[])
    assert any(literal(span) in literal(clause) for clause in intent.unsupported_requirements)
    assert not intent.hard_filters.brand
    assert intent.hard_filters.weight_max is None and intent.hard_filters.drop_max is None


def test_existing_price_limitation_is_not_duplicated_or_rewritten():
    clause='قیمت کفش حداکثر ۵ میلیون تومان'
    intent=validate_intent({'semantic_query':'Shoes under the stated price', 'unsupported_requirements':[clause]},clause+' باشه',[])
    assert intent.unsupported_requirements==[clause]


def test_recovered_price_clause_uses_the_specific_price_clarification():
    intent=validate_intent({'semantic_query':'Shoes priced under 5 million toman only.',
                            'evidence':{'budget':'زیر 5 میلیون تومان'}},
                           'فقط کفش با قیمت زیر 5 میلیون تومان میخوام',[])
    assert intent.unsupported_requirements and all(price_only_requirement(c) for c in intent.unsupported_requirements)


@pytest.mark.parametrize('message', [
    'کفش ارزان و بادوام میخوام',
    'Nike Pegasus 41',
    'ترجیحا قیمت زیر 5 میلیون تومان باشه',
    'قیمت زیر 5 میلیون تومان مهم نیست',
    'Preferably under 100 dollars',
])
def test_soft_irrelevant_or_nonnumeric_price_mentions_are_not_mandatory(message):
    intent=validate_intent({'semantic_query':'Suitable footwear'},message,[])
    assert intent.unsupported_requirements==[]
