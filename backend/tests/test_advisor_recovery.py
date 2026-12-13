from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.ai import AIJob
from app.services import advisor_graph, ai_runtime
from app.services.search_intent import IntentUnavailable
from sqlalchemy import select


def test_failed_operation_reconciles_without_reexecution(client, store, monkeypatch):
    calls = []
    def fail(*args, **kwargs):
        calls.append(True)
        raise IntentUnavailable('synthetic failure before provider admission')
    monkeypatch.setattr(advisor_graph, 'run', fail)
    state = client.get('/api/advisor/session').json()
    body = dict(request_id=str(uuid4()), version=state['version'], action='message', message='کفش پیاده‌روی')
    first = client.post('/api/advisor/turn', json=body)
    assert first.status_code == 503
    recovery = first.json()['error']['recovery']
    assert recovery['status'] == 'failed' and recovery['action'] == 'new_attempt'
    assert recovery['session']['version'] == state['version']
    second = client.post('/api/advisor/turn', json=body)
    assert second.json()['error']['recovery']['status'] == 'failed'
    assert len(calls) == 1
    changed = client.post('/api/advisor/turn', json={**body, 'message': 'متن متفاوت'})
    assert changed.status_code == 409 and len(calls) == 1
    operation = store[0].scalar(select(AIJob).where(AIJob.kind == 'turn'))
    operation.payload = dict(operation.payload, provider_admitted=True)
    store[0].commit()
    assert client.post('/api/advisor/turn', json=body).json()['error']['recovery']['status'] == 'uncertain'
    assert len(calls) == 1
    operation.status = 'running'
    operation.lease_until = datetime.now(timezone.utc) + timedelta(seconds=60)
    store[0].commit()
    assert client.post('/api/advisor/turn', json=body).json()['error']['recovery']['status'] == 'running'
    assert len(calls) == 1


def test_lost_success_is_recovered_without_second_turn(client, monkeypatch):
    calls = []
    def success(state, *args, **kwargs):
        calls.append(True)
        return state
    monkeypatch.setattr(advisor_graph, 'run', success)
    state = client.get('/api/advisor/session').json()
    body = dict(request_id=str(uuid4()), version=state['version'], action='message', message='کفش پیاده‌روی')
    first = client.post('/api/advisor/turn', json=body)
    second = client.post('/api/advisor/turn', json=body)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() and len(calls) == 1


def test_admission_tracker_records_only_admitted_calls(monkeypatch):
    with ai_runtime.track_admissions() as admitted:
        with ai_runtime.provider_call('synthetic', 'fake'):
            pass
    assert admitted == [True]


def test_provider_timeout_is_uncertain_and_never_automatically_rebilled(client, monkeypatch):
    calls = []
    def timeout(*args, **kwargs):
        calls.append(True)
        with ai_runtime.provider_call('synthetic_timeout', 'fake'):
            raise TimeoutError('synthetic provider timeout')
    monkeypatch.setattr(advisor_graph, 'run', timeout)
    state = client.get('/api/advisor/session').json()
    body = dict(request_id=str(uuid4()), version=state['version'], action='message', message='کفش پیاده‌روی')
    for _ in range(2):
        result = client.post('/api/advisor/turn', json=body)
        recovery = result.json()['error']['recovery']
        assert recovery['status'] == 'uncertain' and recovery['action'] == 'edit'
        assert recovery['session']['version'] == state['version']
    assert len(calls) == 1
