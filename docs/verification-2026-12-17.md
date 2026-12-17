# End-to-end verification, December 17

Scoped local verification completed. A contract pass is not proof of live-model quality,
physical shoe authenticity, current external inventory, or public deployment readiness.
Private receipts are under `.local/final-audit-20261217/`; they must not be committed.

## Prioritized corrections

1. Reproduced three false-green summary paths before fixing them. Duplicate or
   out-of-range trial numbers and a pass status contradicting its rubric checks can
   no longer certify completion. Unknown selected IDs, missing/non-boolean checks
   and invalid trial types fail the integrity gate. Corrupt results receive no final
   quality score. Exact, unrounded task/family scoring is unchanged.
2. Reproduced numeric zero being accepted as boolean false by a quality target.
   Quality, guidance and price comparisons now use the evaluator's type-aware
   equivalence. Source eligibility retains its existing stricter type comparison.
3. Reproduced future-dated offer observations appearing as current inventory and
   delivered prices. SQL offer filters and response presentation now require the
   observation time to have arrived. Future records retain historical evidence but
   expose unknown current stock and no delivered total.
4. Added three manually specified regression cases for current, future and expired
   public offer presentation. Version v6.10 retains all 317 v6.9 cases byte-for-byte
   at the JSON case level, including consumed splits. Current scope is 320 cases,
   208 free and 112 live; the full live admission cap remains 121. Evaluator version
   is v6.10-result-integrity; the score formula remains task-family-exact-v3.
   CI now runs all free cases rather than only the regression split. Use
   `make eval-offline-all` for the same local scope.
5. Browser tests reproduced overlapping old/new hero photos in reduced-motion
   mode. That mode now renders one immediate static photo outside AnimatePresence;
   normal sliding and 2.5-second autoplay remain intact. Updated stale browser
   assertions for the price-analysis button, distinct status regions, quality
   controls and time-dependent inventory. No gold expectation was relaxed to make
   a defective application response pass.

6. The actual interrupted run exposed a CLI recovery deadlock: an expired lease
   blocked creation before the worker could recover it. The CLI now marks expired
   runs interrupted before creating its own free run. It never claims/resumes old
   paid work; active leases still block. Two crash-state tests failed before the fix,
   then passed; a third protects active live queues. Historical results are retained.

## Fresh evidence and scope

| Check | Observed result |
| --- | --- |
| Backup recovery | All 35 tables and migration 013 restored into a new disposable database; content digests matched |
| Stored retrieval assets | 1167 products, 2334 CLIP vectors, 1167 E5 vectors and 1167 cached images verified; no re-embedding or catalog writes |
| Real cached encoders | Pinned local models loaded; query/image re-encoding and named-identity retrieval checks passed; no provider calls |
| Strict semantic startup | Isolated HTTP readiness reported semantic required=true/status=ready and 1167 shoes |
| Catalog and commerce services | All 1167 cards/details and 13134 offer responses matched stored identities, prices and temporal inventory policy |
| Current domestic coverage | 932 domestic listings, 379 linked models, 41 models with eligible fresh snapshots, 788 models without a domestic link at capture time |
| Backend/tool tests | 904/904 passed in one final run, 113.42s, on a separate small PostgreSQL cluster; earlier interrupted runs are not counted as passes |
| Frontend unit tests | 74 passed; ESLint, TypeScript and production build passed |
| Free evaluation | Final stable v6.10 full run 208/208, gate PASS, score100, zero provider calls on both the restored snapshot and the original1167-product catalog; latest full result is recorded in the admin panel. Earlier source-drift/recovery runs remain incomplete |
| Browser | 195/195 passed in one full paced Chrome run across desktop/tablet/mobile, 9.5min, no retries/skips. Prior failed runs retained. Final CLI-only patch is covered by all904 backend tests |
| Boundaries and credentials | Architecture and worktree credential checks passed; no new dependencies or migration |
| Dependencies | pip check passed; npm audit reported zero production advisories. OSV rejected the71 pinned Python-package query with HTTP403; Python advisory verification remains incomplete |
| Original DB after recovery | Migration013,1167shoes,13134offers,3501vectors and zero invalid public indexes confirmed read-only |
| Normal local site | Restarted on8000/5173, HTTP200; semantic required=true/status=ready. Existing env file unchanged; auto eval creation off, normal admin worker/FX refresh on process-only |
| Metis connectivity | Non-inference HTTPS models endpoint timed out after 5 seconds; zero inference calls used in this audit |

Service audits checked stored-source-to-response fidelity, not every seller's live
website or the truth of every original source measurement. Retrieval identity tests
are not human relevance judgments. Browser tests include explicitly mocked model/
admin fixtures where declared; actual local authentication and read-only API paths
are also exercised. Paced browser traffic does not establish production latency or
load capacity. Existing main/orbit JavaScript chunk-size warnings remain. No line/branch coverage
percentage is claimed. An optional handler probe could not enumerate FastAPI included
routers and is not used as verification evidence. `make architecture`/`make secrets`
were blocked by missing macOS developer tools; their underlying Python checks passed.

## Resource constraints

The host had roughly 1–3 GiB fluctuating free space. A reset stopped PostgreSQL;
a later disk-full event caused recovery during concurrent test runs. These are
recorded as failed/incomplete runs, never as application quality passes. The user
requested lower test resource use instead of freeing personal files. Verification
therefore ran heavy phases sequentially, paced browser requests below the unchanged
application limit and used a separate disposable test-only PostgreSQL cluster
with 16 MiB buffers and a 64 MiB WAL target. Normal fsync/full-page writes are retained;
the WAL target is not a hard disk quota. All904 tests completed with normal durability; no temporary test schemas remained.
The test clone, small cluster, copied access files and audit-owned pytest temp directory
were removed after receipts were saved. The final cluster allocation after clean
shutdown was139636736bytes; task receipts/helpers occupy about9MiB. No original data,
private backup or personal file was deleted. The normal local site remains running.

## Remaining release requirements

- Restore working Metis connectivity and run a newly and explicitly budgeted full
  live evaluation on the final fingerprint. A free contract pass or older live score
  cannot substitute for this result.
- Obtain independent human review of gold and buyer outcomes. Existing labels remain
  needs_human_review; an agent's code review is not independent human approval.
- Collect more exact domestic product/size/stock observations. Links alone are not
  buyability. Price-only authenticity thresholds remain uncalibrated; no unsupported
  original/master/high-copy label or country is invented.
- Complete the blocked Python advisory scan through an accessible trusted advisory
  service; npm/pip compatibility checks do not substitute for it.
- Supply actual staging/hosting and encrypted off-host backup destinations. Internet
  TLS/proxy/container behavior and off-host disaster recovery remain unverified.
