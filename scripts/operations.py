"""Explicit local maintenance: daily verified backup and bounded due-source refresh.

No model calls. install-macos is an explicit opt-in user LaunchAgent installer.
The private state file feeds the protected admin dataset health report.
"""
import argparse
import json
import os
import plistlib
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from database import ROOT, backup, check_bundle, config

STATE = ROOT / '.local/operations'
LABEL = 'com.rad.shoes.maintenance'


def status():
    p = STATE / 'status.json'
    if not p.exists():
        return {'status': 'not_run'}
    return json.loads(p.read_text())


def run():
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    now = datetime.now(timezone.utc)
    record = dict(started_at=now.isoformat(), status='running', paid_calls=0)
    errors = []
    # Backup and source jobs fail independently; a source failure must not stop backups.
    try:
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
    try:
        from app.importers.refresh_stores import run_cycle
        from app.services.buying_pilot import POLICY
        folder = STATE/now.strftime('%Y%m%dT%H%M%SZ')
        args = SimpleNamespace(output=folder, reviews=None, audit_dir=None, market='iran',
                               shoe_ids=POLICY['shoe_ids'], retailer=None, due_only=True, limit=40,
                               queue_state=STATE/'attempts.json', apply=True)
        run_cycle(args)
        report = json.loads((folder/'report.json').read_text())
        record['updated_observations'] = sum(x['status']=='updated' for x in report['outcomes'])
        record['attempted_observations'] = len(report['outcomes'])
        record['refresh_finished_at'] = datetime.now(timezone.utc).isoformat()
    except Exception as error:
        errors.append(dict(stage='refresh', error_type=type(error).__name__))
    record.update(status='degraded' if errors else 'completed', errors=errors,
                  finished_at=datetime.now(timezone.utc).isoformat())
    temporary = STATE/'status.tmp'
    temporary.write_text(json.dumps(record,indent=2)+'\n')
    temporary.replace(STATE/'status.json')
    print(json.dumps(record))
    return 1 if errors else 0


def install():
    if sys.platform != 'darwin':
        raise SystemExit('Use the documented cron/systemd schedule on this platform.')
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    folder = Path.home()/'Library/LaunchAgents'
    folder.mkdir(parents=True,exist_ok=True)
    target = folder/(LABEL+'.plist')
    if target.exists():
        raise SystemExit('Existing maintenance agent preserved. Inspect it before changing the schedule.')
    data = dict(Label=LABEL, ProgramArguments=[str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/operations.py'),'run'],
                WorkingDirectory=str(ROOT),StartInterval=21600,RunAtLoad=False,
                EnvironmentVariables=dict(PYTHONPATH=str(ROOT/'backend'),PATH='/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin'),
                StandardOutPath=str(STATE/'worker.log'),StandardErrorPath=str(STATE/'worker-error.log'),
                ProcessType='Background')
    with target.open('xb') as stream:
        plistlib.dump(data,stream)
    os.chmod(target,0o600)
    subprocess.run(['launchctl','bootstrap',f'gui/{os.getuid()}',str(target)],check=True)
    print('Installed per-user six-hour maintenance. First run occurs at the scheduled interval; no model calls.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['run','status','install-macos'])
    args=parser.parse_args()
    os.umask(0o077)
    if args.command=='run':
        return run()
    if args.command=='install-macos':
        install()
    else:
        print(json.dumps(status()))
    return 0


if __name__=='__main__':
    sys.exit(main())
