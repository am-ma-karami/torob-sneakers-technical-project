"""Production controls under isolated PostgreSQL schemas, never a paid API."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.models.advisor import AdvisorSession
from app.models.ai import AIBudget, AIJob, AIMetric, ProductImageVersion
from app.schemas.search import HardFilters, Preferences, SearchIntent
from app.services import advisor_graph, ai_jobs, ai_maintenance, ai_runtime, recommendations
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker


def factory(store):
    return sessionmaker(store[0].get_bind(), expire_on_commit=False)


def test_shared_atomic_budgets_under_load(store, monkeypatch):
    monkeypatch.setattr(ai_runtime.get_settings(), 'ai_calls_per_minute', 7)
    monkeypatch.setattr(ai_runtime.get_settings(), 'ai_calls_per_day', 100)
    context = dict(subject='synthetic-load-subject', factory=factory(store))
    def call(_):
        try:
            ai_runtime.reserve(context)
            return 'accepted'
        except ai_runtime.AIQuotaExceeded:
            return 'limited'
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(call, range(100)))
    assert outcomes.count('accepted') == 7 and outcomes.count('limited') == 93
    store[0].rollback()
    counts = list(store[0].scalars(select(AIBudget.used)))
    assert counts == [7, 7, 7]  # rejected reservations rolled all counters back


def test_provider_releases_read_transaction_and_records_usage(store):
    session = store[0]
    peer = SimpleNamespace(client=SimpleNamespace(host='synthetic-peer'), headers={})
    with ai_runtime.request_scope(session, peer):
        session.scalar(select(func.count()).select_from(AdvisorSession))
        with ai_runtime.provider_call('unit', 'mock') as usage:
            assert not session.in_transaction()
            usage.update(input_tokens=10, output_tokens=3)
    metric = session.scalar(select(AIMetric))
    assert metric.input_tokens == 10 and metric.output_tokens == 3
    assert metric.status == 'ok'


def test_pending_writes_are_never_committed_to_make_an_ai_call(store):
    session = store[0]
    peer = SimpleNamespace(client=None, headers={})
    with ai_runtime.request_scope(session, peer):
        session.add(AIBudget(key='unrelated', used=1, expires_at=datetime.now(timezone.utc)))
        with pytest.raises(RuntimeError, match='pending_database_writes'):
            with ai_runtime.provider_call('unit', 'mock'):
                pytest.fail('called provider')
    session.rollback()
    assert session.get(AIBudget, 'unrelated') is None


def test_explanation_claim_is_cached_and_owned(store, monkeypatch):
    session = store[0]
    calls = []
    identifier = ai_jobs.enqueue(session, 'owner-a', dict(kind='recommendation', identifiers=[]))
    session.commit()
    monkeypatch.setattr('app.services.rag_generation.answer', lambda *a, **kw: calls.append(1) or {'answer': 'mock'})
    with pytest.raises(ai_jobs.JobUnavailable):
        ai_jobs.explain(session, 'owner-b', identifier)
    session.rollback()
    assert ai_jobs.explain(session, 'owner-a', identifier)['response']['answer'] == 'mock'
    assert ai_jobs.explain(session, 'owner-a', identifier)['status'] == 'complete'
    assert calls == [1]


def test_running_explanation_never_automatically_rebills(store, monkeypatch):
    session = store[0]
    identifier = ai_jobs.enqueue(session, 'owner', {})
    row = session.get(AIJob, identifier)
    row.status, row.lease_until = 'running', datetime.now(timezone.utc) - timedelta(seconds=1)
    session.commit()
    monkeypatch.setattr('app.services.rag_generation.answer', lambda *a, **kw: pytest.fail('repeated paid work'))
    assert ai_jobs.explain(session, 'owner', identifier) == {'status': 'unavailable'}


def test_deferred_search_returns_cards_before_generation(client, monkeypatch):
    monkeypatch.setattr(recommendations, 'extract_intent', lambda *a: SearchIntent(semantic_query='shoes').model_dump())
    monkeypatch.setattr('app.services.search.query_vector', lambda *a: [1.] + [0.] * 511)
    calls = []
    monkeypatch.setattr('app.services.rag_generation.answer', lambda *a, **kw: calls.append(1) or {'answer': 'mock'})
    response = client.post('/api/search', json={'q': 'shoes', 'defer_explanation': True}).json()
    assert response['items'] and not calls
    identifier = response['explanation_job_id']
    assert client.post('/api/search/explanation/'+identifier).json()['status'] == 'complete'
    assert calls == [1]
    assert client.post('/api/search/explanation/'+identifier).json()['status'] == 'complete'
    assert calls == [1]


def test_advisor_does_not_hold_row_lock_during_interpretation(client, store, monkeypatch):
    state = client.get('/api/advisor/session').json()
    def interpret(*args):
        with Session(store[0].get_bind()) as other:
            assert other.scalar(select(AdvisorSession).with_for_update(nowait=True))
        return SearchIntent(hard_filters=HardFilters(category=['running-shoes']), preferences=Preferences(weight='light'), semantic_query='light shoes')
    monkeypatch.setattr(advisor_graph, 'extract_turn', interpret)
    request = dict(request_id=str(uuid4()), version=state['version'], message='دویدن سبک')
    assert client.post('/api/advisor/turn', json=request).status_code == 200
    assert client.post('/api/advisor/turn', json=request).json()['version'] == 1


def test_cleanup_is_bounded_and_preserves_live_state(store):
    session = store[0]
    now = datetime.now(timezone.utc)
    for i in range(5):
        session.add(AIJob(id=str(uuid4()), owner='synthetic', kind='explanation', payload={}, status='pending',
                         expires_at=now + timedelta(hours=1) if i == 0 else now - timedelta(hours=1)))
    session.commit()
    assert ai_maintenance.cleanup(factory(store), now=now, batch=2)['ai_jobs'] == 2
    assert ai_maintenance.cleanup(factory(store), now=now, batch=2)['ai_jobs'] == 2
    assert ai_maintenance.cleanup(factory(store), now=now)['ai_jobs'] == 0
    assert session.scalar(select(func.count()).select_from(AIJob)) == 1


def test_changed_image_bytes_are_excluded_even_at_same_url(store):
    from app.embeddings.spec import MODEL_KEY
    from app.models.embeddings import ProductEmbedding
    from app.repositories import recommendations as repo
    session = store[0]
    # Reuse the established descriptor contract rather than create another vector space.
    from app.repositories.embeddings import ensure_model
    ensure_model(session)
    products = repo.eligible(session, HardFilters())[:1]
    docs = repo.evidence(session, products)
    sid = products[0].id
    doc = docs[sid]
    session.add(ProductEmbedding(shoe_id=sid, model_key=MODEL_KEY, modality='image', embedding=[1.]+[0.]*511,
        content_hash='a'*64, provenance={'source_url': doc.image_url, 'photo': {'sha256': 'a'*64}}))
    session.add(ProductImageVersion(shoe_id=sid, url=doc.image_url, sha256='b'*64, checked_at=datetime.now(timezone.utc)))
    session.flush()
    assert repo.semantic_scores(session, docs, [1.]+[0.]*511)[sid] == {}


def test_admin_ai_metrics_requires_auth(client):
    assert client.get('/api/admin/analytics/ai').status_code == 401


@pytest.mark.parametrize('release_delay, expected_status', [(.2, 200), (None, 409)])
def test_admitted_turn_handles_competing_admission_lock(client, store, monkeypatch, release_delay, expected_status):
    from threading import Event, Timer

    locked, release = Event(), Event()
    local_factory = factory(store)
    state = client.get('/api/advisor/session').json()
    calls = []
    competitors = []

    def competing_admission():
        with local_factory() as other:
            other.scalar(select(AdvisorSession).with_for_update())
            locked.set()
            assert release.wait(5)
            other.rollback()

    with ThreadPoolExecutor(max_workers=1) as pool:
        def finish_graph(saved, *args, **kwargs):
            calls.append(1)
            competitors.append(pool.submit(competing_admission))
            assert locked.wait(5)
            if release_delay is not None:
                Timer(release_delay, release.set).start()
            return saved

        monkeypatch.setattr(advisor_graph, 'run', finish_graph)
        request = dict(request_id=str(uuid4()), version=state['version'], message='برای دویدن')
        try:
            response = client.post('/api/advisor/turn', json=request)
        finally:
            release.set()
            for future in competitors:
                future.result(timeout=5)
        assert response.status_code == expected_status
        if expected_status == 200:
            assert response.json()['version'] == 1
        assert client.post('/api/advisor/turn', json=request).status_code == expected_status
        assert calls == [1]


def test_http_load_with_real_database_and_no_paid_calls(store, monkeypatch):
    import asyncio
    import json
    import os
    import time
    from collections import Counter
    from pathlib import Path

    import httpx
    import numpy as np
    from app.db.session import get_session
    from app.main import app, windows

    local_factory = factory(store)
    def independent_session():
        with local_factory() as session:
            yield session
    def delayed_intent(*args):
        time.sleep(.05)
        return SearchIntent(hard_filters=HardFilters(category=['running-shoes']), semantic_query='running shoes')
    monkeypatch.setattr(advisor_graph, 'extract_turn', delayed_intent)
    app.dependency_overrides[get_session] = independent_session
    windows.clear()
    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url='http://testserver') as client:
            state = (await client.get('/api/advisor/session')).json()
            slots = asyncio.Semaphore(8)
            async def request(index):
                async with slots:
                    started = time.perf_counter()
                    if index < 20:
                        response = await client.post('/api/advisor/turn', json=dict(version=state['version'],
                            request_id=str(uuid4()), message='برای دویدن'))
                        group = 'advisor_race'
                    else:
                        response = await client.post('/api/search', json=dict(hard_filters={'category':['running-shoes']}))
                        group = 'manual_search'
                    return group, response.status_code, (time.perf_counter()-started)*1000
            return await asyncio.gather(*(request(i) for i in range(100)))
    try:
        outcomes = asyncio.run(run())
    finally:
        app.dependency_overrides.clear()
    assert sum(code == 200 for group, code, _ in outcomes if group == 'advisor_race') == 1
    assert all(code == 409 for group, code, _ in outcomes if group == 'advisor_race' and code != 200)
    assert all(code == 200 for group, code, _ in outcomes if group == 'manual_search')
    report = dict(requests=100, concurrency=8, paid_calls=0, environment='isolated schema, ASGI, four fixture shoes, mocked intent',
        groups={group: dict(statuses=dict(Counter(str(code) for g,code,_ in outcomes if g == group)),
            p50_ms=round(float(np.percentile([ms for g,_,ms in outcomes if g == group],50)),2),
            p95_ms=round(float(np.percentile([ms for g,_,ms in outcomes if g == group],95)),2))
            for group in ['advisor_race','manual_search']})
    if os.environ.get('AI_LOAD_REPORT'):
        Path(os.environ['AI_LOAD_REPORT']).write_text(json.dumps(report,indent=2)+'\n')


def test_forwarded_peer_is_ignored_without_authenticated_proxy(store, monkeypatch):
    from pydantic import SecretStr
    monkeypatch.setattr(ai_runtime.get_settings(), 'ai_proxy_secret', SecretStr('synthetic-proxy-key-'+'x'*32))
    def subject(headers):
        peer = SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'), headers=headers)
        with ai_runtime.request_scope(store[0], peer):
            return ai_runtime._request.get()['subject']
    original = subject({})
    assert subject({'x-real-ip':'192.0.2.1'}) == original
    assert subject({'x-real-ip':'192.0.2.1','x-rad-proxy-key':'wrong'}) == original
    assert subject({'x-real-ip':'192.0.2.1','x-rad-proxy-key':'synthetic-proxy-key-'+'x'*32}) != original
    assert subject({'x-real-ip':'not-an-ip','x-rad-proxy-key':'synthetic-proxy-key-'+'x'*32}) == original


def test_photo_failure_backoff_does_not_invent_hash_or_starve_queue(store, monkeypatch):
    seen = []
    def unavailable(doc, *args, **kwargs):
        seen.append(doc.shoe_id)
        raise ValueError('synthetic_photo_unavailable')
    monkeypatch.setattr(ai_maintenance, 'primary_photo', unavailable)
    for _ in range(2):
        assert ai_maintenance.refresh_images(factory(store), batch=1) == dict(refreshed=0, changed=0)
    assert len(set(seen)) == 2
    assert store[0].scalar(select(func.count()).select_from(ProductImageVersion)) == 0
    with pytest.raises(ValueError):
        ai_maintenance.refresh_images(factory(store), batch=0)
