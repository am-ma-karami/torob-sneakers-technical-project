"""Protected persisted telemetry on isolated schemas, including evaluator negative controls."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.admin import create_user
from app.core import observability as core
from app.evaluations.dataset import digest, load_suite, select_cases
from app.evaluations.schema import SCORE_VERSION
from app.models.observability import AITrace, ObservabilityEvaluation
from app.repositories import observability as repository
from app.services import observability as service
from app.services import observability_checks as checks
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def telemetry(store, monkeypatch):
    session = store[0]
    monkeypatch.setattr(service, 'factory', sessionmaker(session.get_bind(), expire_on_commit=False))
    return session


def record(**extra):
    with core.correlation() as current:
        with core.stage('controlled_stage'):
            core.event('ai_outcome', outcome='ok', raw_input='PRIVATE_SENTINEL')
    result = {k: v for k, v in current.items() if k not in {'started_perf', 'events'}}
    result.update(operation='search', route='/api/search', http_status=200, elapsed_ms=120)
    result.update(extra)
    return result


def login(client, session):
    create_user(session, 'observer', 'isolated-test-password')
    session.commit()
    r = client.post('/api/admin/login', json={'username': 'observer', 'password': 'isolated-test-password'})
    assert r.status_code == 200
    return r.json()['csrf_token']


def test_sink_roundtrip_source_filters_expiry_parent_and_pagination(telemetry):
    parent = record()
    service.persist(parent)
    service.persist(record(parent_trace_id=parent['id'], operation='explanation'))
    service.persist(record(), source='evaluation')
    service.persist(record(started_at=(datetime.now(timezone.utc)-timedelta(days=31)).isoformat()))
    telemetry.expire_all()
    total, rows, population = repository.window(telemetry, 168)
    assert total == len(rows) == len(population) == 2
    root, children = repository.detail(telemetry, parent['id'])
    assert len(children) == 1 and children[0].parent_trace_id == root.id
    assert 'PRIVATE_SENTINEL' not in str(root.detail)
    data = service.listing(telemetry, 168)
    assert data['summary']['request_count'] == 1
    assert data['summary']['trace_count'] == 2
    assert service.listing(telemetry, 168, offset=20)['summary'] == data['summary']
    assert service.listing(telemetry, 168, operation='advisor')['total'] == 0


def test_expired_children_and_roots_are_not_exposed(telemetry):
    parent = record()
    service.persist(parent)
    child = record(parent_trace_id=parent['id'], started_at=(datetime.now(timezone.utc)-timedelta(days=31)).isoformat())
    service.persist(child)
    assert repository.detail(telemetry, child['id']) is None
    assert repository.detail(telemetry, parent['id'])[1] == []


def test_persistence_failure_is_fail_open(monkeypatch):
    class Broken:
        def begin(self):
            raise RuntimeError('PRIVATE_DATABASE_DETAILS')
    monkeypatch.setattr(service, 'factory', Broken())
    before = service._health['failed']
    service.persist(record())
    assert service._health['failed'] == before + 1


def test_snapshot_and_history_immutable_with_version_marking(telemetry, monkeypatch):
    first = checks.run(telemetry)
    second = checks.run(telemetry)
    assert first['id'] != second['id']
    assert first['summary']['score'] == 100 and first['summary']['calls'] == 0
    assert telemetry.scalar(select(func.count()).select_from(ObservabilityEvaluation)) == 2
    saved = telemetry.get(ObservabilityEvaluation, first['id'])
    before = deepcopy(saved.snapshot)
    changed = deepcopy(checks.suite())
    changed['cases'][0]['expected']['request_count'] = 999
    monkeypatch.setattr(checks, 'suite', lambda: changed)
    assert checks.public(saved)['current'] is False
    assert saved.snapshot == before


def test_admin_auth_csrf_gold_run_and_demo_never_writes_traffic(client, store):
    for path in ['', '/demo', '/contracts', '/evaluations', '/traces/'+'a'*32]:
        assert client.get('/api/admin/observability'+path).status_code == 401
    assert client.post('/api/admin/observability/evaluations', json={}).status_code == 401
    session = store[0]
    token = login(client, session)
    assert client.post('/api/admin/observability/evaluations', json={}).status_code == 403
    response = client.post('/api/admin/observability/evaluations', json={}, headers={'X-CSRF-Token': token})
    assert response.status_code == 200
    assert response.json()['summary']['passed'] == len(checks.suite()['cases'])
    assert client.get('/api/admin/observability/evaluations').json()['items'][0]['id'] == response.json()['id']
    assert client.get('/api/admin/observability/contracts').json()['suite']['cases'][0]['expected']
    demo = client.get('/api/admin/observability/demo')
    assert demo.status_code == 200 and demo.json()['demo'] is True
    assert session.scalar(select(func.count()).select_from(AITrace)) == 0
    assert client.get('/api/admin/observability').json()['summary']['availability']['value'] is None
    assert client.get('/api/admin/observability?hours=999').status_code == 422
    assert client.get('/api/admin/observability/traces/not-an-id').status_code == 404


def test_public_http_request_persists_but_admin_polling_does_not(client, telemetry):
    r = client.post('/api/search', json={'mode': 'advanced', 'hard_filters': {'brand': ['adidas']}})
    assert r.status_code == 200
    telemetry.expire_all()
    trace = telemetry.get(AITrace, r.headers['X-Request-ID'])
    assert trace.operation == 'search' and trace.http_status == 200
    assert any(e['event'] == 'search_outcome' for e in trace.detail['records'])
    before = telemetry.scalar(select(func.count()).select_from(AITrace))
    client.get('/api/admin/observability')
    assert telemetry.scalar(select(func.count()).select_from(AITrace)) == before


def fake_run(**updates):
    cases = select_cases(load_suite(), 'live', 'all')
    version = service.runtime_version()
    fields = dict(id=str(uuid4()), mode='live', profile='all', status='completed',
        provenance=dict(version, target='all', case_ids=None, score_version=SCORE_VERSION),
        code_hash=version['code_hash'], evaluator_hash=version['evaluator_hash'],
        suite_hash=digest(load_suite().model_dump()), corpus_hash='corpus', repetitions=1,
        suite_snapshot=[c.model_dump() for c in cases], total=len(cases), completed=len(cases),
        summary=dict(selected_cases=len(cases), coverage=1, quality_score=84, gate='fail'),
        created_at=datetime.now(timezone.utc))
    fields.update(updates)
    return SimpleNamespace(**fields)


class FakeRuns:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self, statement):
        # The real query filters live/contract; keep the fake equally scoped.
        params = statement.compile().params
        return [r for r in self.rows if r.mode == params['mode_1']]


def test_focused_pass_does_not_hide_full_failure(monkeypatch):
    import app.evaluations.dataset as dataset
    monkeypatch.setattr(dataset, 'corpus_fingerprint', lambda session: 'corpus')
    full = fake_run()
    subset = fake_run(provenance=dict(full.provenance, case_ids=['one_case']),
                      summary=dict(full.summary, gate='pass', quality_score=100))
    quality = service.quality_runs(FakeRuns([subset, full]))
    assert quality['live']['id'] == full.id
    assert quality['live']['gate'] == 'fail' and quality['live']['score'] == 84
    assert quality['live']['current_version'] is True
    assert quality['contract'] is None


@pytest.mark.parametrize('change', ['model', 'prompt_hash', 'options', 'score_version', 'corpus', 'code', 'suite', 'evaluator'])
def test_incompatible_eval_never_qualifies_as_current(monkeypatch, change):
    import app.evaluations.dataset as dataset
    monkeypatch.setattr(dataset, 'corpus_fingerprint', lambda session: 'corpus')
    row = fake_run()
    if change in {'model', 'prompt_hash', 'options', 'score_version'}:
        row.provenance[change] = 'different'
    else:
        setattr(row, {'code': 'code_hash', 'corpus': 'corpus_hash', 'suite': 'suite_hash', 'evaluator': 'evaluator_hash'}[change], 'different')
    assert service.quality_runs(FakeRuns([row]))['live']['current_version'] is False


def test_over_cap_window_has_no_subset_kpi(telemetry, monkeypatch):
    monkeypatch.setattr(repository, 'window', lambda *args, **kwargs: (5001, [], [None]*5001))
    result = service.listing(telemetry)
    assert result['population_complete'] is False and result['summary'] is None and result['cost'] is None


def test_new_incomplete_full_run_does_not_hide_behind_older_pass():
    complete = fake_run(summary=dict(selected_cases=len(select_cases(load_suite(), 'live', 'all')), coverage=1, quality_score=100, gate='pass'))
    incomplete = fake_run(status='failed', completed=0, summary={'gate': 'incomplete'})
    result = service.quality_runs(FakeRuns([incomplete, complete]))['live']
    assert result['id'] == incomplete.id
    assert result['score'] is None and result['current_version'] is False


def test_eval_target_trace_is_linked_and_excluded_from_public_kpis(telemetry):
    from app.evaluations.targets import execute
    case = next(c for c in select_cases(load_suite(), 'contract', 'all') if c.id == 'guard_flipped_weight')
    case = case.model_copy(update={'reference': {}})
    _, actual = execute(case, telemetry)
    row = telemetry.get(AITrace, actual['trace_id'])
    assert row is not None and row.source == 'evaluation'
    assert row.operation == 'evaluation' and row.detail['case_id'] == case.id
    assert service.listing(telemetry)['summary']['trace_count'] == 0


def test_deferred_explanation_links_only_owned_server_payload_and_does_not_repeat(telemetry, monkeypatch):
    from app.services import ai_jobs, rag_generation
    calls = []
    def answer(session, **kwargs):
        calls.append(kwargs)
        assert '_trace_link' not in kwargs
        return {'generation_source': 'deterministic'}
    monkeypatch.setattr(rag_generation, 'answer', answer)
    with core.correlation() as parent:
        identifier = ai_jobs.enqueue(telemetry, 'isolated-owner', {'kind': 'answer'})
        telemetry.commit()
    with core.correlation() as foreign:
        with pytest.raises(ai_jobs.JobUnavailable):
            ai_jobs.explain(telemetry, 'different-owner', identifier)
        assert foreign['parent_trace_id'] is None
        telemetry.rollback()
    for _ in range(2):
        with core.correlation() as child:
            assert ai_jobs.explain(telemetry, 'isolated-owner', identifier)['status'] == 'complete'
            assert child['parent_trace_id'] == parent['id']
    assert len(calls) == 1


def test_failed_target_retains_trace_link_without_changing_error_class(telemetry):
    from app.evaluations.runner import _traced_target
    from app.evaluations.targets import MissingPrerequisite, execute
    case = select_cases(load_suite(), 'contract', 'all')[0]
    case = case.model_copy(update={'reference': {'unavailable': 'controlled_missing_fixture'}})
    actual = {}
    with pytest.raises(MissingPrerequisite):
        _traced_target(execute, case, telemetry, actual)
    row = telemetry.get(AITrace, actual['trace_id'])
    assert row.source == 'evaluation' and row.outcome == 'evaluation_error'
    assert row.detail['case_id'] == case.id
