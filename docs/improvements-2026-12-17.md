# Prioritized product improvements, December17

## 1. Buying evidence

Baseline actual DB:1167 models,932 domestic listings,379 linked models,788 gaps,
zero fresh eligible domestic models. Bounded first capture40:27 validated updates,
13 ambiguous snapshots left untouched. Immutable histories and source ownership
preserved. Second scheduled-maintenance preview40:25 validated updates. Freshness
is recomputed from actual timestamps, never changed merely to make coverage green.

The admin dataset panel now reports engineering goals for the top20 catalog-score
models, fresh count and explicit low-coverage/zero-fresh alarms. The initial target
is80%; catalog score is a priority heuristic, not measured customer demand. Source
failures and missing links still require independent research. Do not claim full
Iranian coverage or current stock from a successful crawl.

## 2. Human buyer assessment

Existing authenticated/CSRF-protected review forms now include optional, manually
entered top-three relevance, fresh buyability and three-question outcome. Stored
JSON review fields require no migration. Per-run metrics deduplicate trials, show
coverage and disagreement, and keep unreviewed dimensions unknown. No historical
gold or split is changed. [Manual review protocol](buyer-review-protocol.md) specifies
24 inputs and expected behavior, pending independent labels/review.

## 3. Price interpretation

Runtime comparison exposes the versioned engineering policy, exact thresholds and
zero independently labelled calibration samples. `scripts/price_calibration.py`
measures false flags/recall on private independent labels, rejecting duplicates and
invalid ratios. No false training/calibration claim. Seller statements, price signals
and authentication remain distinct. The tool reports measurements without silently
changing the serving policy. Master/high-copy cannot be separated from price alone.

## 4. Missing-data semantics

Match Score now describes observed preference criteria only; when none is observed,
it is null. Data coverage is displayed alongside it. The ranking score retains its
previous conservative evidence lower bound, so deleting measurements cannot boost
a product's rank. The change is versioned and tests compare observed fit, coverage
and unchanged conservative rank. Historical eval records are preserved.

## 5. Operations

`scripts/operations.py run` verifies a completed backup or creates a new full backup
when older than24h, then refreshes at most40 due domestic listings with a persistent
rotation queue. No model key is used for inference, no archive is auto-deleted.
Independent job errors, heartbeat and backup ages feed the protected dataset panel.
The explicit macOS installer registers per-user LaunchAgent
`com.rad.shoes.maintenance`, interval6h, no initial automatic run. This machine's
initial run was executed explicitly. It survives user-login sessions; PG must be
running. Native PG does not acquire an undocumented new reboot service. Sleeping,
logout/offline hosts can delay runs. Monitor overdue state and use a server for
continuous operation. This is not a shared database deployment or off-host backup.

Stop the local schedule with
`launchctl bootout gui/$(id -u)/com.rad.shoes.maintenance`.
The job definition is in the user's Library/LaunchAgents. Inspect before deleting
or replacing it. Private state/logs are under `.local/operations`.
A shared private PostgreSQL server and encrypted off-host copy need the operator's
actual host/storage target; none has been supplied or invented.

## 6. Documentation consistency

[Current eval metadata](eval-current.md) is generated from the dataset selector,
currentlyv6.9/317 cases/205contract/112live/max121calls. CI fails if it drifts.
Older dated measurements remain historical. No claim is made that old scores verify
this version. Existing database-transfer work remains uncommitted with this batch.

## Verification and limits

- Fresh final883 backend/tool tests pass/79.36s;71 frontend tests pass. Initial
  full run had877pass/1failure from a local-date vs UTC fixture; corrected to API UTC
  and repeated completely. Ruff, mypy135 files, TS/ESLint, build, architecture and
  worktree credential/whitespace checks pass. Existing626.69kB orbit chunk warning.
- Full current free suite205/205,gatePASS,score100,p50/p95=12.41/289.92ms,0paid calls.
- Actual old/new scoring comparison4668 cases over1167 real catalog products:
  zero ranking differences,423 display-score differences for missing measurements.
- Bounded refresh80source pages total,52validated observations,29fresh eligible models
  after both stages (baseline0),top20fresh8/20. Linked379 and missing788 are unchanged;
  the80% priority objective is still unmet. Capture/receipts private under
  .local/improvements-20261217 and .local/operations.
- Actual registered per-user LaunchAgent verified; initial maintenance completed.
  The future six-hour wake/reboot behavior and off-host storage are not verified.
- Browser with controlled admin authentication/network responses and actual aggregate
  dataset report at390/1440: no horizontal overflow or JS errors. This verifies panel
  rendering, not real authentication. Existing API/CSRF/review tests cover auth.
- Explicit user-budgeted current live run used7/121calls, all timeouts, then was
  durably cancelled to avoid continued failures. Even non-inference models endpoint
  timed out. GateINCOMPLETE, no quality score,7unknown token records, total token
  consumption/cost unknown. No passing current live-quality claim.
- Independent human labels, price calibration evidence,788missing sources and a
  provisioned central server/encrypted remote backup remain actual unresolved work.

Local API8000 and frontend5173 are running, HTTP ready/200. The readiness response
has semantic required=false/status unchecked; this is not a new verification of
query encoder readiness. Normal admin eval worker is enabled, automatic contract
creation disabled process-only; model runs still require explicit user budget.
Hourly FX refresh is enabled process-only. A new complete private source backup
was verified after the observations and evaluation records were saved.
