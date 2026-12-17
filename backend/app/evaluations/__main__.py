"""CI/operator entry. Default is contract-only; no automatic live API calls."""

import argparse
import json
from pathlib import Path
from time import monotonic, sleep

from app.db.session import SessionLocal
from app.evaluations.runner import run_next
from app.evaluations.schema import RunInput
from app.repositories import evaluations as repository
from app.services.evaluations import create, detail

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--profile", choices=["smoke", "regression", "holdout", "all"], default="regression")
parser.add_argument("--output", type=Path)
args = parser.parse_args()
# Recover expired leases before insertion. Do not claim or resume another run,
# especially a paid run; a non-expired queue still blocks creation as before.
with SessionLocal.begin() as recovery:
    repository.recover(recovery)
with SessionLocal() as session:
    run = create(session, RunInput(mode="contract", profile=args.profile), origin="cli-ci")
deadline = monotonic() + 180
while True:
    # Another worker may finish this run before we poll. Never consume a newly
    # queued admin live run while fulfilling a contract-only CLI command.
    run_next(identifier=run["id"], mode="contract")
    with SessionLocal() as check:
        current = detail(check, run["id"])
    if current["status"] not in ["queued", "running"] or monotonic() > deadline:
        break
    sleep(0.25)
with SessionLocal() as session:
    report = detail(session, run["id"])
text = json.dumps(report, ensure_ascii=False, indent=2, default=str)
if args.output:
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text + "\n")
print(
    json.dumps(
        {"status": report["status"], "mode": report["mode"], "summary": report["summary"]},
        ensure_ascii=False,
        indent=2,
    )
)
raise SystemExit(0 if report["summary"].get("gate") == "pass" else 1)
