"""Hourly bounded source maintenance and daily verified private backup; no AI calls."""
import argparse
import fcntl
import json
import os
import plistlib
import shutil
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from database import ROOT, backup, check_bundle, config

STATE = ROOT / '.local/operations'
LABEL = 'com.rad.shoes.maintenance'
MARKETS = (('iran', 80), ('foreign', 20))


def status():
    p = STATE / 'status.json'
    return json.loads(p.read_text()) if p.exists() else {'status': 'not_run'}


@contextmanager
def run_lock():
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STATE/'run.lock').open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def run():
    with run_lock() as acquired:
        if not acquired:
            print(json.dumps(dict(status='already_running', paid_calls=0)))
            return 0
        return _run()


def _run():
    now = datetime.now(timezone.utc)
    record = dict(started_at=now.isoformat(), status='running', paid_calls=0, markets={})
    errors = []
    try:
        if shutil.disk_usage(STATE).free < 2 * 1024**3:
            raise RuntimeError('insufficient_free_disk_space')
        candidates = sorted(p for p in (ROOT/'.local/backups').glob('*')
                            if p.is_dir() and not p.name.startswith('.'))
        latest = next((p for p in reversed(candidates) if (p/'manifest.json').exists()), None)
        manifest = check_bundle(latest) if latest else None
        if not manifest or now-datetime.fromisoformat(manifest['created_at']) >= timedelta(hours=24):
            latest = backup(config(ROOT/'.env'), ROOT/'.local/backups')
            manifest = check_bundle(latest)
        record['backup_created_at'] = manifest['created_at']
        record['backup_verified_at'] = datetime.now(timezone.utc).isoformat()
    except Exception as error:
        errors.append(dict(stage='backup', error_type=type(error).__name__))
    from app.importers.refresh_stores import run_cycle
    from app.services.buying_pilot import POLICY
    for market, limit in MARKETS:
        try:
            if shutil.disk_usage(STATE).free < 2 * 1024**3:
                raise RuntimeError('insufficient_free_disk_space')
            folder = STATE/now.strftime('%Y%m%dT%H%M%S%fZ')/market
            args = SimpleNamespace(output=folder, reviews=None, audit_dir=None, market=market,
                                   shoe_ids=None, priority_ids=POLICY['shoe_ids'], retailer=None,
                                   due_only=True, limit=limit, apply=True,
                                   queue_state=STATE/('attempts.json' if market=='iran' else 'attempts-foreign.json'))
            run_cycle(args)
            report = json.loads((folder/'report.json').read_text())
            outcomes = report['outcomes']
            result = dict(attempted=len(outcomes), updated=sum(x['status']=='updated' for x in outcomes),
                          review_required=sum(x['status']!='updated' for x in outcomes))
            record['markets'][market] = result
            if outcomes and not result['updated']:
                errors.append(dict(stage='refresh_'+market, error_type='NoVerifiedObservations'))
        except Exception as error:
            errors.append(dict(stage='refresh_'+market, error_type=type(error).__name__))
    record['updated_observations'] = sum(r['updated'] for r in record['markets'].values())
    record['attempted_observations'] = sum(r['attempted'] for r in record['markets'].values())
    record['refresh_finished_at'] = datetime.now(timezone.utc).isoformat()
    finished = datetime.now(timezone.utc)
    record.update(status='degraded' if errors else 'completed', errors=errors,
                  finished_at=finished.isoformat(),
                  next_due_at=(finished.replace(minute=0, second=0, microsecond=0)+timedelta(hours=1)).isoformat())
    temporary = STATE/'status.tmp'
    temporary.write_text(json.dumps(record,indent=2)+'\n')
    temporary.chmod(0o600)
    temporary.replace(STATE/'status.json')
    print(json.dumps(record))
    return 1 if errors else 0


def launchagent():
    return dict(Label=LABEL, ProgramArguments=[str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/operations.py'),'run'],
                WorkingDirectory=str(ROOT),StartCalendarInterval={'Minute':0},RunAtLoad=True,
                EnvironmentVariables=dict(PYTHONPATH=str(ROOT/'backend'),PATH='/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin'),
                StandardOutPath=str(STATE/'worker.log'),StandardErrorPath=str(STATE/'worker-error.log'),
                ProcessType='Background')


def install(replace=False):
    if sys.platform != 'darwin':
        raise SystemExit('Use the documented cron/systemd schedule on this platform.')
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    folder = Path.home()/'Library/LaunchAgents'
    folder.mkdir(parents=True,exist_ok=True)
    target = folder/(LABEL+'.plist')
    original = target.read_bytes() if target.exists() else None
    if target.exists():
        old=plistlib.loads(target.read_bytes())
        if not replace:
            raise SystemExit('Existing maintenance agent preserved. Use --replace for a reviewed upgrade.')
        if old.get('Label')!=LABEL or old.get('ProgramArguments',[])[:2]!=launchagent()['ProgramArguments'][:2]:
            raise SystemExit('Refusing to replace an unrelated LaunchAgent.')
        saved=STATE/('launchagent-before-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.plist')
        saved.write_bytes(target.read_bytes())
        saved.chmod(0o600)
        outcome=subprocess.run(['launchctl','bootout',f'gui/{os.getuid()}/{LABEL}'],capture_output=True)
        if outcome.returncode not in {0,3,113}:
            raise SystemExit('Could not unload existing scheduler; original configuration preserved.')
    temporary=target.with_suffix('.tmp')
    with temporary.open('wb') as stream:
        plistlib.dump(launchagent(),stream)
    temporary.chmod(0o600)
    temporary.replace(target)
    try:
        subprocess.run(['launchctl','bootstrap',f'gui/{os.getuid()}',str(target)],check=True)
    except subprocess.CalledProcessError:
        if original is not None:
            target.write_bytes(original)
            target.chmod(0o600)
            subprocess.run(['launchctl','bootstrap',f'gui/{os.getuid()}',str(target)],capture_output=True)
        else:
            target.unlink()
        raise SystemExit('Scheduler upgrade failed; original configuration restored.') from None
    print('Installed hourly calendar maintenance with run-at-load and a single-run lock; no model calls.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['run','status','install-macos'])
    parser.add_argument('--replace',action='store_true',help='Upgrade only this checkout\'s existing maintenance agent')
    args=parser.parse_args()
    if args.replace and args.command!='install-macos':
        parser.error('--replace requires install-macos')
    os.umask(0o077)
    if args.command=='run':
        raise SystemExit(run())
    if args.command=='status':
        print(json.dumps(status()))
        return
    install(replace=args.replace)


if __name__=='__main__':
    main()
