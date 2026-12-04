# Observability delivery plan and evidence gates

2026-12-04 follow-up. Builds on the existing local trace/admin implementation,
without new infrastructure, dependencies or paid inference. Implementation was
initially local; the later authorized publication is tracked in the evidence report.
Prior work and staging must be preserved. Each stage is conditional on the previous
stage's actual result; no plan item is a claim of completion.

| Stage | Goal and implementation | Acceptance gate | Status |
| --- | --- | --- | --- |
| 1 — recording correctness | Reproduce cancelled spans, cancellation before HTTP start and lazy runtime fingerprint; preserve fail-open sink and safe metadata | Cancellation never records success/invented HTTP500; runtime fingerprint initialized at startup; sink failure preserves response; original40 gold unchanged/pass | Passed:4 red reproductions fixed;75 scoped tests pass |
| 2 — actionable diagnostics | If1 passes, isolate current/all runtime code versions; group timings/errors by actual stage and provide representative trace links | Isolated DB fixtures exclude older versions by default and pagination does not change totals; nested durations are never added together; p95/error counts have explicit populations | Passed:70 scoped tests; later model/options refinement23 tests pass |
| 3 — deterministic alerts | If2 yields trustworthy aggregates, evaluate policy warnings with sample counts, thresholds, unknown/no-data and collector-failure scope | Manually authored fixed inputs/expected results cover healthy/breach/boundary/small-sample/incomplete-window; no auto-generated labels; metric check score remains separate from model quality | Passed:104 scoped tests; v2 gold67/67; original40 unchanged/pass; mypy104 pass |
| 4 — presentation and verification | Integrate version controls, stage diagnostics and warnings into existing protected RTL admin; write operational explanation | Auth/CSRF, desktop/mobile fixtures, error/no-data, unit checks, architecture/secrets/types/build and free shoe eval; measured local results documented | Passed:539 backend,38 frontend,12 browser journeys;116 free eval and67 manual contracts; real protected-panel check |

Initial targets remain provisional RAD policy; minimum30 samples is a display caution,
not statistical confidence or an industry standard. No external notifications/export,
production SLO certification or current live-model accuracy is implied. Model quality
still requires a separately budgeted full admin evaluation. Independent human review
of synthetic gold remains pending.

## Results that changed the next step

Stage1 reproduced4 concrete recording defects: nested cancelled spans and provider
admissions were tagged successful, cancellation before HTTP start appeared as500,
and runtime versioning was lazy instead of initialized at startup. The existing
post-response sink-failure isolation passed unchanged. The fixes preserve actual
HTTP delivery and propagate cancellation, rather than turning it into normal success.

Stage2 first reproduced2 gaps (missing stage aggregates and mixed source versions).
After its gate passed, final presentation review also reproduced a configuration-only
change mixing4 models/options/prompt populations despite identical code. SQL now
matches all4 runtime identity fields and preserves historical all-version access.
No data rewrite, vector refresh or migration was needed.

Stage3 added27 explicitly handwritten input/expected contracts before execution.
They cover stage timing, cancellation, threshold equality, rounding, low samples,
incomplete population, collector failure and a fully measured healthy fixture.
The grader now fails a calculation exception without printing its message or
aborting the rest of the run. No model is used as a judge for these objective rules.

Stage4 follows the existing Persian RTL Glass Studio interface. It adds a version
selector, actionable policy assessments, stage evidence table and trace links;
cancellation has its own label. Initial browser assertions incorrectly assumed a
single mount GET; React StrictMode can cancel/repeat that read. The assertion now
checks exact allowed scope transitions while retaining all actual UI behaviour checks.
No gold label was loosened to make a model pass.

## Final measured checkpoint

[Machine-readable evidence](observability-validation-2026-12-04.json): final539 backend
tests passed/58.03s,38 frontend unit tests passed,12 desktop/mobile browser journeys
passed/18.1s,116/116 free shoe contracts and67/67 manual telemetry contracts passed.
No paid model calls. Free contract targetp50=4.75ms/p95=484.83ms and wall=13.6325s
are not live LLM timings. Ruff/mypy104/ESLint/TypeScript/build/architecture/secrets
passed (existing3D chunk warning;5 historical architecture adapter exceptions).
Actual protected API and sign-in verified12 policy checks and67 gold cases with
no JS error or mobile page overflow. Server restarted on source86ff2571; local
health/ready and schema010 confirmed,1167 shoes preserved. No new migration,
embedding refresh, dependency or model/prompt/ranking change. Git publication was
subsequently authorized; its actual status is recorded in the evidence report.

## Next evidence gate beyond this local delivery

Use actual opt-in traffic to calibrate these provisional SLOs and separately budget
a full current-model eval. Before public operations, choose the deployment/monitoring
environment and measure real capacity, collector coverage/overhead and external
alert delivery. Those are future gates, not silently marked complete by local tests.
