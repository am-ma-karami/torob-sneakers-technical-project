# AI, memory and Iranian-source engineering — 2026-12-05

> Dated delivery checkpoint, not a current release certificate. Current architecture,
> bounded-agent behavior and development workflow: [agentic engineering](agentic-engineering.md).
> Current counts: [generated eval reference](eval-current.md). Latest recorded local
> results and open live-model/human/deployment gates: [verification](verification-2026-12-17.md).

This delivery improves the existing architecture. No dependency, migration, catalog/
offer import, vector replacement, paid inference, publication or deployment was
performed. Earlier local commerce/security edits are preserved.

## Context and purchasing evidence

After results, **«گزینه اول رو تو ایران از کجا بخرم؟»** resolves the first position
against server-owned results. The new `stores` attribute retrieves only selected
IDs' Iranian evidence. `dataset_quality.store_summaries` supplies link/snapshot counts,
minimum dated toman price and seller-claim/unknown states. `rag_context.build` creates
exact claims and mandatory caveats; `rag_generation` renders them deterministically.
No LLM call is needed for an explicit result reference and this answer. An isolated
HTTP conversation test covers ownership, review/confirmation, the correct product,
dated price, and preserved adidas requirement.

No full transcript, raw HTML, arbitrary URLs or vectors enter this context. Existing
nine-product/six-attribute bounds remain. Facts are fetched again for the selected
IDs, not copied from an old chat. Semantic source hashes reject reuse after relevant
price/count/declaration changes; product hash and exact claim guards remain.

`core/retailer_evidence.assess` classifies source quality; it does not replace SQL
shoe eligibility. A usable snapshot needs an approved direct product URL, reviewed
identity, IR market/country, non-future/unexpired in-stock observation and positive
IRT/IRR price. IRT is toman; IRR/10 is toman. Catalog-title-only identity, unknown
stock, missing price, expired/future dates and forged hosts cannot be promoted.
This does not certify live availability, size/color, authenticity or warehouse stock.
Price/photo/brand nationality cannot establish authenticity or manufacturing country.
Existing reviewed quality UI and separately requested price hypotheses remain separate.

## Memory engineering

Two reproduced defects are fixed. A pending foam question no longer overrides an
explicit breathability/materials question: `advisor_references.resolve` inherits
pending attributes only for messages without an explicit recognized attribute.
Ordinal-only replies still inherit the unanswered question. Mixed scopes clarify.

`previous_requirements=None` no longer crashes. `advisor_memory.result_requirements`
uses a scoped copy: current legacy fallback may use current intent; missing historical
requirements become explicitly unknown, without current brand/weight restrictions.
A historical limitation is mandatory. Typed state, snapshots, constraints, owner/
version/idempotency and lease checks remain.

Repository MEMORY was compacted1195→233 lines at the rewrite checkpoint. The complete
prior text is preserved verbatim beneath an archive header in
`docs/history/engineering-checkpoints-through-2026-12-05.md`, original SHA-256
`600085ff2c7f5c081e0ef403a10ca5ce5f8b9eedbfad195322af5b9ddff84d1a`.
Current facts/permissions/next actions are separated from old commands/counts/budgets.
No project context was copied into global Codex memory/configuration.

## Multi-model and multimodal policy

| Component | Role | Authority |
| --- | --- | --- |
| Multilingual E5,384D | Persian/technical semantic text | Fresh same-product text evidence |
| CLIP,512D | Existing appearance retrieval and missing-E5 text fallback | Photo/spec similarity, not authenticity |
| Shared LangChain/Metis/gpt-6-luna | Interpretation and validated language | No SQL/IDs/authorization/ranking authority |
| SQL/Python | Eligibility/engineering scores | Independently enforced |

`services/model_policy.py` exposes these roles. Previously one valid E5 vector could
suppress technical CLIP fallback for all remaining products, and surviving CLIP text
was discarded. Fallback is now per-product: fresh E5 replaces that product's CLIP
text; other fresh CLIP text survives. Technical image weight stays0. Different vector
spaces are not averaged. Existing query-aware score weights combine bounded scores.
`model_policy` response metadata and content-free `retrieval_channel` trace events
record actual coverage.

Controlled before/after fixture: CLIP text similarity.7 restores10.5 ranking points
for a missing-E5 product under the unchanged coefficient; Match Score is unchanged.
Complete-E5 technical requests still skip CLIP. Recipes, data and coefficients stay.
This is not a new image-upload feature, VLM authenticity detector or human relevance
benchmark. No live model-quality improvement is claimed.

## Iranian data operations and admin UI

**`/admin?section=dataset`**, backed by authenticated `GET /api/admin/dataset`, shows
whole-catalog denominator, linked models, usable buying snapshots, missing models,
per-retailer refresh/identity/price/unknown-quality issues, up to30 missing examples,
stored vector counts and model roles. Counts overlap; no invented overall accuracy
score. Stale-heavy sources sort first. Report time uses Iran timezone/Latin digits.
There are loading/error/retry states, keyboard refresh and responsive tables. Cache
is30s with explicit refresh; requests are no-store and never call a paid model.

`make dataset-quality` writes the same read-only report to ignored
`.local/dataset-quality.json`. It performs no source fetch/import/approval/vector write.
Recorded population:1167 models,928 domestic links from19 source retailer identities,
379 linked models,788 without a domestic URL;31 had usable buying snapshots at audit
time. This changes with time and is not live stock. Existing13127 offers,3845 variants,
27048 measurements,2334 CLIP and1167 E5 vectors remain; Alembic stays011.

Priority source examples: RedKicks397 listings needing refresh, Shikpoush120, NPStyle85,
MahabadKatoni74, Padoon46. This queue does not authorize merely extending TTLs or
marking listings in stock. All1167 retain historical foreign links.

Primary-source spot checks: [Noorafit's contact page](https://noorafit.com/contact-us/)
states its Shiraz storefront; [Original Rahrow](https://originalrahrow.com/) exposes
variable products with selection links and toman prices. Neither contact information
nor homepage prices prove per-size purchasable inventory. NPStyle was inaccessible
through the browsing tool; this is not evidence that it has no stock. No new seller,
mapping, price or inventory row was admitted from these checks.

Next: refresh primary product pages; independently review generation/GTX/width/age,
explicit currency, active purchasable variations, IR-local dispatch and product-specific
quality statements. Preserve URL/hash/time/review decisions, dry-run existing imports
then apply approved mappings. Never auto-admit the pending6727 Allsport rows. Aliases,
CLIP similarity, global shop guarantees or price alone are candidate signals, not proof.

## Evaluations and verification

Three initial tests failed: pending-topic loss, null historical-memory crash and
discarded missing-E5 fallback. They pass after fixes. Default suite **v6.2** has247
cases:136 free/111 live. All227 v6.1 cases/splits/files remain unchanged.20 author-written
regression golds contain8 references/memory cases plus12 Iranian-source contracts.
Expected eligibility, URL trust, freshness, exact toman value and reasons are written
independently, not derived from candidate output. Positive controls accompany expiry,
future dates, stock, price, currency, identity and host-suffix failures. `source` is a
deterministic task under RAG/all admin targets.

Evaluator v5-source-contracts makes old baselines incompatible rather than silently
regrading them. A deliberately corrupted assessor must fail. One new mixed-scope
case initially expected the wrong clarification hint; its new-only gold was corrected
to the already frozen previous-scope convention, retaining clarify/no positions.
No historical gold or holdout changed. Human calibration and new live measurements
remain pending; old budgets are not renewed by this work.

- Full final backend640 pass/61.60s; frontend44 pass/2.55s.
- Focused source/memory/model23 pass; focused eval/observability58 pass.
- Final Chromium desktop/mobile dataset panel2 pass/3.0s, keyboard refresh/no overflow.
  An initial browser count assertion included StrictMode's extra initial fetch;
  corrected to assert one increment for the requested refresh. Layout inspected.
- CLI run1576fc9c-386d-4cf5-a15e-5e236489c7a2:136/136, gate pass,0calls/cost,
  target p50/p95=9.98/383.05ms. Startup d4ce65b0 also passed136/136 free.
  These measure deterministic contracts, not actual LLM language/relevance accuracy.
- Architecture/secrets/Ruff/mypy116/ESLint/TypeScript/build pass; existing3D chunk-size
  warning remains. No dependencies or actual paid calls were added.

Receipts/screenshots stay ignored under `.local/ai-engineering-*` and
`.local/dataset-quality-*`. The local backend was restarted with the authorized worker
and no generic proxy-header trust. Public Docker/Nginx/TLS/container behavior remains
unverified; security/deployment caveats in docs/http-security.md still apply.
