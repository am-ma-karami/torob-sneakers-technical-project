"""Lifecycle reproductions: cancellation is distinct from success and sink failure."""
import asyncio

import pytest
from app.core import observability as core
from app.core.config import get_settings
from app.main import app
from fastapi.testclient import TestClient


def test_cancelled_nested_stages_are_never_success():
    with core.correlation() as current:
        with pytest.raises(asyncio.CancelledError):
            with core.stage('outer'):
                with core.stage('inner'):
                    raise asyncio.CancelledError()
    assert [s['status'] for s in current['spans']] == ['cancelled', 'cancelled']
    assert all(s['error_category'] == 'CancelledError' for s in current['spans'])
    assert current['records'][-1]['status'] == 'cancelled'


def test_cancelled_http_before_response_is_not_an_invented_500():
    saved = []
    async def cancelled(scope, receive, send):
        with core.stage('graph_interpret'):
            raise asyncio.CancelledError()
    async def noop(*args):
        pass
    scope = {'type': 'http', 'method': 'POST', 'path': '/api/advisor/turn'}
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(core.CorrelationMiddleware(cancelled, saved.append)(scope, noop, noop))
    assert len(saved) == 1
    assert saved[0]['http_status'] == 0
    assert saved[0]['cancelled'] is True
    assert saved[0]['records'][-2]['outcome'] == 'cancelled'


def test_broken_sink_does_not_change_delivered_response():
    sent = []
    async def application(scope, receive, send):
        await send({'type': 'http.response.start', 'status': 200, 'headers': [(b'x-request-id', b'untrusted')]})
        await send({'type': 'http.response.body', 'body': b'{"preserved":true}'})
    async def send(value):
        sent.append(value)
    async def receive():
        return {'type': 'http.request', 'body': b''}
    def broken(record):
        assert len(sent) == 2  # Sink must be after delivery, never in the business transaction.
        raise RuntimeError('PRIVATE_SINK_DETAILS')
    asyncio.run(core.CorrelationMiddleware(application, broken)(
        {'type': 'http', 'method': 'POST', 'path': '/api/search'}, receive, send))
    assert sent[0]['status'] == 200 and sent[1]['body'] == b'{"preserved":true}'
    headers = dict(sent[0]['headers'])
    assert headers[b'x-request-id'] != b'untrusted' and len(headers[b'x-request-id']) == 32


def test_runtime_version_is_frozen_at_startup_before_serving(monkeypatch):
    calls = []
    monkeypatch.setattr(get_settings(), 'fx_auto_refresh', False)
    monkeypatch.setattr('app.services.observability.runtime_version', lambda: calls.append('startup'))
    with TestClient(app) as client:
        assert calls == ['startup']
        assert client.get('/api/health').status_code == 200
    assert calls == ['startup']


def test_cancelled_provider_attempt_is_not_reported_successful():
    from app.services.ai_runtime import provider_call
    with core.correlation() as current:
        with pytest.raises(asyncio.CancelledError):
            with provider_call('controlled_test', 'fixture'):
                raise asyncio.CancelledError()
    call = next(e for e in current['records'] if e['event'] == 'ai_call')
    assert call['status'] == 'cancelled' and call['admitted'] is True
