"""Maintenance contracts: scheduling, bounded coverage and truthful failure state."""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest


@pytest.fixture
def ops(tmp_path,monkeypatch):
    scripts=Path(__file__).parents[1]
    monkeypatch.syspath_prepend(str(scripts))
    spec=importlib.util.spec_from_file_location('rad_operations_test',scripts/'operations.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.STATE=tmp_path/'operations'
    module.STATE.mkdir()
    monkeypatch.setattr(module,'config',lambda *_:{})
    monkeypatch.setattr(module,'backup',lambda *_:tmp_path/'bundle')
    monkeypatch.setattr(module,'check_bundle',lambda *_:{'created_at':datetime.now(timezone.utc).isoformat()})
    return module


def test_calendar_schedule_catches_up_at_load_and_does_not_use_lossy_interval(ops):
    schedule=ops.launchagent()
    assert schedule['RunAtLoad'] is True
    assert schedule['StartCalendarInterval']=={'Minute':0}
    assert 'StartInterval' not in schedule


def test_maintenance_refreshes_all_reviewed_models_iran_first_then_foreign(ops,monkeypatch):
    from app.importers import refresh_stores
    calls=[]
    def cycle(args):
        calls.append(args)
        args.output.mkdir(parents=True)
        (args.output/'report.json').write_text(json.dumps({'applied':True,'outcomes':[{'status':'updated'}]}))
    monkeypatch.setattr(refresh_stores,'run_cycle',cycle)
    assert ops.run()==0
    assert [a.market for a in calls]==['iran','foreign']
    assert all(a.shoe_ids is None and a.due_only and a.apply for a in calls)
    assert 0<calls[1].limit<calls[0].limit<=100
    assert calls[0].queue_state!=calls[1].queue_state
    result=ops.status()
    assert result['markets']['iran']['updated']==1 and result['markets']['foreign']['updated']==1
    assert result['next_due_at']>result['finished_at']
    due=datetime.fromisoformat(result['next_due_at'])
    assert (due.minute,due.second,due.microsecond)==(0,0,0)


def test_one_market_failure_does_not_stop_the_other_or_report_success(ops,monkeypatch):
    from app.importers import refresh_stores
    seen=[]
    def cycle(args):
        seen.append(args.market)
        if args.market=='iran':
            raise ValueError('synthetic source failure')
        args.output.mkdir(parents=True)
        (args.output/'report.json').write_text(json.dumps({'outcomes':[]}))
    monkeypatch.setattr(refresh_stores,'run_cycle',cycle)
    assert ops.run()==1
    assert seen==['iran','foreign']
    result=ops.status()
    assert result['status']=='degraded'
    assert any(e['stage']=='refresh_iran' for e in result['errors'])


def test_all_unverified_observations_are_not_reported_as_healthy(ops,monkeypatch):
    from app.importers import refresh_stores
    def cycle(args):
        args.output.mkdir(parents=True)
        (args.output/'report.json').write_text(json.dumps({'outcomes':[{'status':'review_required','reason':'source_unavailable'}]}))
    monkeypatch.setattr(refresh_stores,'run_cycle',cycle)
    assert ops.run()==1
    assert ops.status()['status']=='degraded'
    assert all(m['updated']==0 and m['review_required']==1 for m in ops.status()['markets'].values())


def test_concurrent_run_preserves_previous_status_without_network(ops,monkeypatch):
    from app.importers import refresh_stores
    previous={'status':'completed','finished_at':'2026-01-01T00:00:00+00:00'}
    (ops.STATE/'status.json').write_text(json.dumps(previous))
    monkeypatch.setattr(refresh_stores,'run_cycle',lambda *_:pytest.fail('concurrent refresh'))
    with ops.run_lock() as acquired:
        assert acquired
        assert ops.run()==0
    assert ops.status()==previous


def test_scheduler_upgrade_rolls_back_if_bootstrap_fails(ops,tmp_path,monkeypatch):
    import plistlib
    import subprocess
    from types import SimpleNamespace
    monkeypatch.setattr(ops.sys,'platform','darwin')
    monkeypatch.setattr(ops.Path,'home',lambda:tmp_path)
    folder=tmp_path/'Library/LaunchAgents'
    folder.mkdir(parents=True)
    target=folder/(ops.LABEL+'.plist')
    old={**ops.launchagent(),'RunAtLoad':False,'StartInterval':21600}
    original=plistlib.dumps(old)
    target.write_bytes(original)
    calls=[]
    def command(args,**kwargs):
        calls.append(args)
        if args[1]=='bootstrap' and len(calls)==2:
            raise subprocess.CalledProcessError(1,args)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(ops.subprocess,'run',command)
    with pytest.raises(SystemExit,match='restored'):
        ops.install(replace=True)
    assert target.read_bytes()==original
    assert len(calls)==3 and calls[-1][1]=='bootstrap'


def test_scheduler_never_overwrites_an_unrelated_job(ops,tmp_path,monkeypatch):
    import plistlib
    monkeypatch.setattr(ops.sys,'platform','darwin')
    monkeypatch.setattr(ops.Path,'home',lambda:tmp_path)
    folder=tmp_path/'Library/LaunchAgents'
    folder.mkdir(parents=True)
    target=folder/(ops.LABEL+'.plist')
    original=plistlib.dumps({'Label':ops.LABEL,'ProgramArguments':['some-other-command']})
    target.write_bytes(original)
    monkeypatch.setattr(ops.subprocess,'run',lambda *_a,**_k:pytest.fail('must not unload another job'))
    with pytest.raises(SystemExit,match='unrelated'):
        ops.install(replace=True)
    assert target.read_bytes()==original
