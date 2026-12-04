"""Independent handwritten gold and negative controls; no paid inference."""
from copy import deepcopy

import pytest
from app.core import observability as core
from app.services import observability_checks as checks


@pytest.mark.parametrize('case', checks.suite()['cases'], ids=lambda c: c['id'])
def test_handwritten_metric_and_privacy_gold(case):
    results, summary = checks.evaluate({'cases': [case]})
    assert results[0]['passed'], results[0]['checks']
    assert summary['calls'] == 0
    assert summary['scope'] == 'telemetry_contracts_not_model_accuracy'


def test_grader_rejects_wrong_metric_and_missing_path():
    case = deepcopy(next(c for c in checks.suite()['cases'] if c['id'] == 'success'))
    case['expected'] = {'availability.value': 0, 'not_a_metric': None}
    result, summary = checks.evaluate({'cases': [case]})
    assert result[0]['checks'] == {'availability.value': False, 'not_a_metric': False}
    assert summary['gate'] == 'fail' and summary['score'] == 0


@pytest.mark.parametrize('snapshot', [{'cases': []}, {'cases': [{'id': 'empty', 'expected': {}}]}])
def test_empty_or_unscored_gold_cannot_pass(snapshot):
    with pytest.raises(ValueError):
        checks.evaluate(snapshot)


def test_duplicate_gold_cannot_inflate_score():
    case = checks.suite()['cases'][0]
    with pytest.raises(ValueError):
        checks.evaluate({'cases': [case, case]})


def test_bounds_and_nested_context_do_not_leak():
    with core.correlation() as outer:
        core.event('decision', phase='review')
        with core.correlation() as inner:
            core.event('decision', phase='results')
        assert core.trace.get() is outer
        for _ in range(140):
            with core.stage('bounded'):
                core.event('decision', phase='review')
    assert len(outer['records']) == 128
    assert len(outer['spans']) == 128
    assert outer['dropped_spans'] == 12 and outer['dropped_events'] > 0
    assert outer['id'] != inner['id'] and len(inner['records']) == 1
    assert core.trace.get() is None


def test_redaction_rejects_nonfinite_containers_and_credentials():
    assert core.safe_attributes(dict(input_tokens=float('nan'), output_tokens=float('inf'),
        phase=['secret'], model='Bearer a-private-fixture-credential-abcdef', raw='private')) == {}


def test_server_only_parent_link_requires_nonzero_trace_identifier():
    with core.correlation() as current:
        for invalid in [None, '', '0'*32, 'f'*16, 'not-a-trace']:
            core.link_trace(invalid)
            assert current['parent_trace_id'] is None
        core.link_trace('b'*32)
        assert current['parent_trace_id'] == 'b'*32


def test_private_exception_code_cannot_escape_into_spans():
    class PrivateError(Exception):
        code = 'user private message with credentials'
    with core.correlation() as current:
        with pytest.raises(PrivateError):
            with core.stage('controlled'):
                raise PrivateError('PRIVATE_SENTINEL')
    assert current['spans'][0]['error_category'] == 'PrivateError'
    assert 'credentials' not in str(current) and 'PRIVATE_SENTINEL' not in str(current)


def test_original_v1_gold_is_preserved_in_v2_and_still_passes():
    import json
    original = json.loads(checks.GOLD.with_name('contracts-v1.json').read_text())
    current = checks.suite()
    assert len(original['cases']) == 40 and len(current['cases']) == 67
    assert current['cases'][:40] == original['cases']
    assert checks.evaluate(original)[1]['passed'] == 40


def test_broken_metric_is_recorded_as_failed_case_not_a_false_pass_or_abort(monkeypatch):
    def broken(*args):
        raise ValueError('PRIVATE_ERROR_SENTINEL')
    monkeypatch.setattr(checks, 'summarize', broken)
    results, summary = checks.evaluate({'cases': [checks.suite()['cases'][0]]})
    assert summary['gate'] == 'fail' and summary['score'] == 0
    assert results[0]['error_category'] == 'ValueError'
    assert not any(results[0]['checks'].values())
    assert 'PRIVATE_ERROR_SENTINEL' not in str(results)
