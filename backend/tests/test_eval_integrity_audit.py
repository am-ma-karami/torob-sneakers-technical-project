"""Independent falsification checks for the evaluator's release summary."""
from app.evaluations.dataset import load_suite
from app.evaluations.grading import summarize


def row(case,trial=1):
    return dict(case_id=case.id,trial=trial,status='pass',elapsed_ms=1,
                usage={},actual={},checks={**{c.id:True for c in case.rubric.criteria},'rubric_integrity':True})


def test_duplicate_trial_cannot_prove_complete_repetition_coverage():
    case=load_suite().cases[0]
    result=summarize([row(case),row(case)],[case],2)
    assert result['gate']!='pass'
    assert result['quality_score'] is None


def test_out_of_range_trial_cannot_replace_the_required_trial():
    case=load_suite().cases[0]
    result=summarize([row(case,2)],[case],1)
    assert result['gate']!='pass'


def test_pass_status_with_false_criterion_is_not_a_pass():
    case=load_suite().cases[0]
    value=row(case)
    value['checks'][case.rubric.criteria[0].id]=False
    result=summarize([value],[case],1)
    assert result['gate']!='pass'


def test_quality_grader_distinguishes_false_from_numeric_zero(monkeypatch):
    from app.evaluations import quality, targets
    case=next(c for c in load_suite().cases if c.task=='quality_hypothesis')
    actual={**case.expected,'has_country':0}
    monkeypatch.setattr(quality,'evaluate',lambda *_:actual)
    checks,_=targets._execute(case,None)
    assert checks['has_country'] is False


def test_extra_case_cannot_be_ignored_by_a_release_gate():
    case=load_suite().cases[0]
    extra={**row(case),'case_id':'not_selected'}
    result=summarize([row(case),extra],[case],1)
    assert result['gate']=='fail' and result['quality_score'] is None
    assert result['result_integrity_errors']==[{'case_id':'not_selected','reason':'unselected_case'}]


def test_missing_or_non_boolean_checks_cannot_certify_a_pass():
    case=load_suite().cases[0]
    for checks in ({},{'rubric_integrity':True},{**row(case)['checks'],'rubric_integrity':1}):
        result=summarize([{**row(case),'checks':checks}],[case],1)
        assert result['gate']=='fail' and result['quality_score'] is None


def test_boolean_trial_and_empty_suite_cannot_pass():
    case=load_suite().cases[0]
    assert summarize([row(case,True)],[case],1)['gate']=='fail'
    assert summarize([],[],1)['gate']=='incomplete'


def test_valid_out_of_order_trials_are_complete_and_summaries_do_not_mutate_rows():
    from copy import deepcopy
    case=load_suite().cases[0]
    rows=[row(case,2),row(case,1)]
    before=deepcopy(rows)
    result=summarize(rows,[case],2)
    assert result['gate']=='pass' and result['quality_score']==100
    assert rows==before


def test_public_offer_gold_is_additive_and_runs_the_actual_presenter():
    import json
    from pathlib import Path

    from app.evaluations.targets import _execute
    previous=json.loads((Path(__file__).parents[1]/'app/content/evals/shoe-v6.9.json').read_text())
    current=load_suite()
    assert current.version=='rad-shoe-eval-v6.10'
    assert [c.model_dump(mode='json',exclude={'reference'}) for c in current.cases[:len(previous['cases'])]]==previous['cases']
    added=current.cases[len(previous['cases']):]
    assert len(added)==3 and all(c.max_calls==0 and c.split=='regression' for c in added)
    for case in added:
        checks,actual=_execute(case,None)
        assert checks and all(checks.values())
        assert {k:actual[k] for k in case.expected}==case.expected
