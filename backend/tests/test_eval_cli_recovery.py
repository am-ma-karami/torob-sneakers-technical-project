"""Offline CLI remains restartable after a worker crash, without rebilling live runs."""
import json
import runpy
import sys
from datetime import timedelta

import pytest
from app.evaluations import runner
from app.evaluations.schema import RunInput
from app.models.evaluations import EvaluationRun
from app.repositories import evaluations as repository
from app.services.evaluations import create
from sqlalchemy.orm import sessionmaker


@pytest.mark.parametrize('status', ['queued', 'running'])
def test_contract_cli_recovers_only_expired_leases_without_resuming_paid_work(store, monkeypatch, tmp_path, status):
    session=store[0]
    old=create(session, RunInput(mode='live', profile='smoke', max_calls=1))
    row=session.get(EvaluationRun,old['id'])
    snapshot=row.suite_snapshot
    row.status=status
    row.lease_until=repository.now()-timedelta(seconds=1)
    session.commit()
    factory=sessionmaker(session.get_bind(),expire_on_commit=False)
    original=runner.run_next
    monkeypatch.setattr('app.db.session.SessionLocal',factory)
    monkeypatch.setattr(runner,'run_next',lambda **kwargs:original(factory,**kwargs))
    output=tmp_path/'cli.json'
    monkeypatch.setattr(sys,'argv',['rad-eval','--profile','smoke','--output',str(output)])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_module('app.evaluations',run_name='__main__')
    assert stopped.value.code==0
    session.expire_all()
    interrupted=session.get(EvaluationRun,old['id'])
    assert interrupted.status=='interrupted' and interrupted.mode=='live'
    assert interrupted.suite_snapshot==snapshot and interrupted.max_calls==1
    assert interrupted.summary['gate']=='incomplete'
    assert interrupted.summary['reason']=='worker_interrupted_no_automatic_rebilling'
    current=json.loads(output.read_text())
    assert current['mode']=='contract' and current['summary']['calls']==0
    assert current['summary']['gate']=='pass'


def test_contract_cli_does_not_bypass_or_claim_an_active_live_queue(store, monkeypatch):
    from app.services.evaluations import EvalConflict

    session=store[0]
    old=create(session, RunInput(mode='live',profile='smoke',max_calls=1))
    factory=sessionmaker(session.get_bind(),expire_on_commit=False)
    monkeypatch.setattr('app.db.session.SessionLocal',factory)
    def forbidden_claim(**_kwargs):
        raise AssertionError('CLI must not claim any run while an active lease owns the queue')
    monkeypatch.setattr(runner,'run_next',forbidden_claim)
    monkeypatch.setattr(sys,'argv',['rad-eval','--profile','smoke'])
    with pytest.raises(EvalConflict):
        runpy.run_module('app.evaluations',run_name='__main__')
    session.expire_all()
    row=session.get(EvaluationRun,old['id'])
    assert row.status=='queued' and row.max_calls==1 and row.completed==0
