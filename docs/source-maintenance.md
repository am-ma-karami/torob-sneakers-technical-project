# Source refresh and local maintenance

The December20 scheduler replaces the old six-hour interval/30-model-only job.
An hourly calendar event and run-at-load invocation give the local macOS job an
opportunity to catch up after login/wake. The machine and PostgreSQL must be available;
this is not a provisioned24/7 service. Calendar wake semantics are described in the
[launchd manual](https://manp.gs/mac/5/launchd.plist).

## Bounded work and evidence

`scripts/operations.py` takes an exclusive process lock. Manual and scheduled runs
cannot overlap; a rejected concurrent run preserves the last completed status.
Backup and source failures are recorded independently. A verified private backup is
created when the latest is older than24h; low disk space prevents new backup/captures.
No database initialization, migration, embeddings, model call or new identity is part
of maintenance. No existing private backup or personal file is automatically deleted.

Each cycle first checks up to80 due Iranian listings, then up to20 foreign listings.
The queue includes all already reviewed exact-product mappings, not just the pilot.
Untouched/least-recently-attempted records rotate before repeated failures; pilot
models take precedence only within equal attempt history. Separate market queues
preserve independent progress. Due-only uses actual expiration; fresh snapshots are
not re-stamped without rereading a source. The raw page/body cap, allowlisted public
hosts, no redirects/retries, four fetch slots and per-retailer failure bound remain.

Only matching, unambiguous product observations are admitted. A changed identity,
unknown currency, unavailable source or ambiguous variant price stays for review.
Unknown inventory remains unknown; explicitly out-of-stock observations can be saved.
Historical observations and absent records are retained. The Iranian local-fulfillment
review exceptions remain excluded. Foreign search/redirect links and unreviewed
identities are not turned into price observations automatically.

The private status includes per-market attempts/updates/review counts, stage failures,
last finish and next expected due time. A nonempty cycle with no verified observations
is degraded, not a healthy refresh. The protected dataset report separately evaluates
actual fresh/buyable coverage; a successful job is not proof every price is current.

## macOS operations

```sh
# Run one bounded cycle; no paid AI. Existing DB/config required.
PYTHONPATH=backend .venv/bin/python scripts/operations.py run
# Read last recorded job result.
PYTHONPATH=backend .venv/bin/python scripts/operations.py status
# Install, or explicitly upgrade this checkout's existing job.
PYTHONPATH=backend .venv/bin/python scripts/operations.py install-macos --replace
```

The installer checks existing job ownership, keeps a private copy of the previous
plist, unloads only that job and restores its configuration if bootstrap fails.
It does not replace an unrelated agent. State/pages/review receipts remain ignored
under `.local/operations`; review storage growth and move private backups off-host.
Scheduled execution starts at load, then on the hour while the system is available.

## December20 verification

A private verified full backup preceded the real refresh. The bounded audit checked
771 due reviewed Iranian mappings:528 distinct listings were admitted (275 explicitly
in stock,253 explicitly out of stock);243 stayed for review. One changed heading was
manually matched to the exact existing model/page hash; a potentially different
Response Runner edition was held. No absent/ambiguous record was replaced with a guess.

Foreign work checked the existing reviewed mappings and100 bounded pilot direct URLs.
Five exact primary-page matches were manually reviewed; two edition mismatches stayed
held. In total9 distinct foreign listings were updated; duplicate observations of the
same Nike Motiva listing are counted once. Unknown stock remains unknown. Blocked,
unstructured, redirect and unreviewed sources do not become fresh prices by inference.

Fresh eligible Iranian buying coverage increased from12 to166 of1167 models at the
recorded check. Linked coverage remains379 models with932 Iranian listings;788 models
still have no approved Iranian link. This is snapshot coverage, not live verification,
all-size inventory or a promise that the full dataset is current. The priority-model
objective remains unmet (9/20 fresh versus80% target).

Fresh validation:924 backend/tool tests passed (84.40s, disposable test database removed),
all208 free evaluation contracts passed through protected admin HTTP (gate100,0 model
calls), Ruff/mypy139/eval-reference/architecture/worktree credential checks and read-only
doctor-db passed. Main site readiness is200 with1167 models and required semantic
encoders ready. No new paid-model quality claim, migration, dependency or re-embedding.
Private capture hashes, timestamps, before payloads, manual reviews and results remain
under `.local/source-refresh-20261220`; the primary backup remains private too.

Real public HTTP verification matched all537 updated listings across233 product/market
routes:source price/currency, stock, freshness and captured timestamp. Read-only content
fingerprints matched the pre-refresh backup for1167 shoes,27048 measurements,3845 variants
and all3501 E5/CLIP vectors/model metadata; all13134 listing identities were retained.
The installed hourly job was observed starting and finishing. Its first due-only pass
then checked80 remaining Iranian and1 foreign listing, admitted0 and reported degraded
with81 items for review. Already fresh observations were excluded; no timestamp was
renewed merely to make the job green. This is a working scheduler with explicit source
coverage failures, not an all-sources-healthy claim. The final calendar-boundary timestamp
adjustment passed the7 scheduler contracts again.
