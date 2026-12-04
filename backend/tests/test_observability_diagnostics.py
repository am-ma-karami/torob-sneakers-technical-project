"""Version and stage diagnostics use independent, fixed expectations."""
from app.models.observability import AITrace
from app.services import observability as service
from app.services.observability_metrics import summarize


def test_stage_timings_are_grouped_without_summing_nested_durations():
    traces = [{'id':'a'*32,'operation':'advisor','http_status':200,'outcome':'review','elapsed_ms':100,
               'spans':[{'name':'graph_interpret','status':'ok','elapsed_ms':100},
                        {'name':'llm_structured','status':'ok','elapsed_ms':80}]},
              {'id':'b'*32,'operation':'advisor','http_status':503,'outcome':'server_error','elapsed_ms':300,
               'spans':[{'name':'llm_structured','status':'error','elapsed_ms':300,'error_category':'TimeoutError'}]}]
    stages = summarize(traces)['stages']
    assert stages['llm_structured'] == dict(count=2,ok=1,errors=1,cancelled=0,unfinished=0,timed=2,
        p50_ms=190,p95_ms=289,error_categories={'TimeoutError':1},example_trace_id='b'*32)
    assert stages['graph_interpret']['p95_ms'] == 100


def test_default_window_only_includes_current_code_version(store, monkeypatch):
    from datetime import datetime, timedelta, timezone
    session = store[0]
    now = datetime.now(timezone.utc)
    current = service.runtime_version()
    for i, version in enumerate([current['code_hash'], 'old-version'], 1):
        session.add(AITrace(id=str(i)*32, operation='search',route='/api/search',http_status=200,
            outcome='ok',started_at=now,elapsed_ms=100,source='public',expires_at=now+timedelta(days=1),
            provenance=dict(current,code_hash=version),detail={'records':[],'spans':[]}))
    session.commit()
    data = service.listing(session)
    assert data['total'] == data['summary']['request_count'] == 1
    assert data['version_scope'] == 'current'
    all_versions = service.listing(session, version_scope='all')
    assert all_versions['total'] == all_versions['summary']['request_count'] == 2
    assert all_versions['version_scope'] == 'all'
    assert service.listing(session, offset=20)['summary'] == data['summary']


def test_current_scope_also_separates_model_prompt_and_options(store):
    from datetime import datetime, timedelta, timezone
    session = store[0]
    now = datetime.now(timezone.utc)
    current = service.runtime_version()
    versions = [current,dict(current,model='different-model'),dict(current,options={'different':True}),dict(current,prompt_hash='different-prompt')]
    for i, version in enumerate(versions, 1):
        session.add(AITrace(id=str(i)*32,operation='search',route='/api/search',http_status=200,
            outcome='ok',started_at=now,elapsed_ms=100,source='public',expires_at=now+timedelta(days=1),
            provenance=version,detail={'records':[],'spans':[]}))
    session.commit()
    assert service.listing(session)['total'] == 1
    assert service.listing(session,version_scope='all')['total'] == 4
