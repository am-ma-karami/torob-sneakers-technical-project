"""Independent outcome and data-quality regressions for the presentation checkpoint."""
import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.evaluations.dataset import load_suite
from app.evaluations.targets import _execute
from app.schemas.search import SearchIntent
from app.services import dataset_quality


def test_guard_eval_detects_wrong_normalized_output_even_when_accepted(store, monkeypatch):
    template = next(c for c in load_suite().cases if c.id == 'guard_weight_ziyad_0')
    case = template.model_copy(update={
        'expected': {'accept': True, 'normalized': {'hard': {}, 'preferences': {'weight': 'light'}, 'unsupported': False}, 'unsupported_exact': []},
    })
    monkeypatch.setattr('app.evaluations.targets.validate_intent', lambda *a: SearchIntent(
        hard_filters={'brand': ['adidas']}, preferences={'weight':'light'}, semantic_query='light shoes'))
    checks, _ = _execute(case, store[0])
    assert checks['acceptance'] is True
    assert checks.get('normalized_intent') is False


def test_catalog_health_uses_actual_denominators_and_preserves_invalid_units(store):
    from app.models.catalog import Measurement
    session=store[0]
    before=dataset_quality.report(session)
    row=session.get(Measurement,(40586,'weight_g'))
    assert row is not None
    old=deepcopy(row.provenance)
    row.unit='kg'
    session.flush()
    after=dataset_quality.report(session)
    assert after['catalog_health']['models']==4
    weight=next(m for m in after['catalog_health']['measurements'] if m['key']=='weight_g')
    prior=next(m for m in before['catalog_health']['measurements'] if m['key']=='weight_g')
    assert weight['valid'] == prior['valid']-1
    assert weight['invalid'] == prior['invalid']+1
    assert weight['valid']+weight['invalid']+weight['missing']==4
    assert row.unit=='kg' and row.provenance==old


def test_v64_preserves_all_prior_cases_and_exposes_declared_gold():
    from app.evaluations.dataset import suite_info
    old=json.loads((Path(__file__).parents[1]/'app/content/evals/shoe-v6.3.json').read_text())
    current=load_suite()
    assert [c.model_dump(exclude_defaults=True) for c in current.cases[:len(old['cases'])]] == [
        type(current.cases[0]).model_validate(c).model_dump(exclude_defaults=True) for c in old['cases']]
    assert len(current.cases)==len(old['cases'])+22
    audit=suite_info()['audit']
    assert audit['normalized_outcome_cases']==14
    assert sum(t['cases'] for t in audit['tasks'])==len(current.cases)
    assert audit['independent_human_reviewed']==0


def test_normalized_judge_rejects_replaced_unsupported_meaning(store,monkeypatch):
    case=next(c for c in load_suite().cases if c.id=='outcome_style_budget')
    monkeypatch.setattr('app.evaluations.targets.validate_intent',lambda *a:SearchIntent(
        semantic_query='style shoes',unsupported_requirements=['Cure foot pain']))
    checks,_=_execute(case,store[0])
    assert checks==dict(acceptance=True,normalized_intent=False)


@pytest.mark.parametrize('bad', [None,['Cure foot pain']])
def test_normalized_contract_cannot_omit_or_contradict_unsupported_gold(bad):
    from app.evaluations.schema import EvalCase
    case=next(c for c in load_suite().cases if c.id=='outcome_soft_foam').model_dump()
    case['expected']['unsupported_exact']=bad
    with pytest.raises(ValueError):
        EvalCase.model_validate(case)
