# RAD — shared project memory

Current notes: **2026-12-22, Asia/Tehran**. Verification is scoped to the checks recorded below. Repository-local context only.
Read AGENTS.md too. Source, current migrations and fresh checks override docs.
Use docs/index.md for focused context; do not read the entire historical archive.

**This checkout is the lightweight public demo.** Use README.md and docs/public-demo.md;
the full-photo/private-database checkpoints below describe the original edition.

## Product, stack and invariants

RAD (راد) is a Persian RTL shoe discovery/comparison product with Iranian/foreign
store links, toman prices, a bounded AI advisor and protected admin reporting.
Backend is **FastAPI, not Django**: Python3.11+, SQLAlchemy2/Pydantic, PostgreSQL18
with pg_trgm/pgvector, Alembic. React19/TypeScript/Vite7/TanStack Query5, Motion/Three.js
frontend; existing CSS Glass Studio design. No new framework/provider/vector database.
LangGraph orchestrates bounded routes; LangChain/Metis uses gpt-6-luna through the
single services/llm.py adapter. All provider clients belong there.

- SQL owns shoe eligibility, Python owns scores/order and verified source facts own
  claims. The model proposes validated structures; no SQL/shell/arbitrary URL/import/
  purchase/admin tools, authorization or invented product IDs.
- Preserve exact generations, GTX/WP, age/width/color identities, measurement origins
  and units. Asker C and Shore A are separate; photo estimates are not lab results.
  Unknown is never zero. Canonical lab facts cannot certify a replica listing.
- Persian RTL, Latin digits, established comparison output and input-driven rotation
  remain except the explicitly requested homepage refresh below. Shared palette now
  charcoal #111315/#1B2024, off-white text #F3F4EF, secondary #A7AFB4 and mint #B8E3CF;
  local fonts remain. Product images/measurement provenance are unchanged.
- Palette completion: shared surface/hover/selected/control-border/overlay/accent
  tokens in frontend/src/glass.css now cover the remaining brand header/cards,
  catalog filters, comparison, gallery controls/dialogs and anatomy UI surfaces.
  pages/finder.css and pages/semantic-search.css use the same charcoal/mint tokens
  for all3 search modes/forms/feedback and keyboard focus; theme.css legacy controls
  consume them too. Brand-directory native scrolling/no-blur performance exception
  is retained. Real photos, official logos, product color swatches, SVG construction
  legend colors and semantic success/error colors remain distinct.
- Dec16 approved catalog studio expansion (base e3de662).
  Only Catalog.tsx opts ShoeCard into catalogPilot.css. Original 10 WebPs and
  catalogPilot.json preserved. 1,157 more lossless WebPs under public/catalog-studio
  use lib/catalogStudio.json [source FNV64 via imageOrientation.ts, content digest,
  width, height] per ID. ProductImage fallback on changed URL/missing derivative.
  VITE_CATALOG_EXPANSION=false restores ten only, VITE_CATALOG_PILOT=false
  disables both after Vite restart/rebuild. No backend/runtime dependency changes.
  scripts/catalog-pilot/build.cjs for pilot, masks.cjs (offline macOS Vision +
  SlimSAM via ONNX, consolidated helper syntax checked; original stages run
  separately), render.cjs + review.json, publish.cjs for expansion. Use fresh
  workdir per source snapshot. Some on-foot cutouts may retain sock/edge traces;
  review changes visually. Backups and Chrome samples under .local/studio-all/
  and .local/pilot-e3de662/. Read-only DB matched 1167/1167 cached IDs + URLs.
  Verified 1167 distinct matching dist files after build (orbit size warning),
  71 frontend tests, lint, typecheck, architecture, worktree credential scan,
  git diff --check passed. Chrome page 2 sample at eight widths 360–1920
  with no overlap, overflow or console errors. No paid calls.
- Homepage anatomy-promotion card stays removed. Home.tsx/home-studio.css now compose
  first-view copy/actions beside the existing photographic3D shoe, live taxonomy/count/
  search, an honest static finder preview and lazy HomeComparison using real metrics.
  HomeComparison cutouts share --shoe-studio-background in ui-polish.css
  with catalogPilot.css; normal blending and soft shadow only in homepage
  preview. Chrome verified at 390/1440, 71 frontend tests, build (chunk size
  warning), architecture and credential scans passed.
  Dec16 home-studio.css centers the hero info below the shoe and stacks the hint,
  rotation controls and picker. Chrome verified alignment at 360/390/680/1024/1440,
  FeaturedShowcase 3/3, architecture and credential checks passed.
  FeaturedShowcase cycles every 2500ms with a 500ms slide left (reverse for
  previous). orbit.ts preloads the next mesh and slides both in one canvas,
  compensating for mirrored display. Motion handles the photo fallback.
  Hovering details temporarily holds playback. Manual selection, rotation and
  details focus pause until Play. Native scroll remains free. Reduced motion keeps
  manual photos only. Model failure falls back to photos.
  Dec16 hero checks passed: 3 FeaturedShowcase Vitest tests (mocked OrbitStage),
  typecheck, lint, diff check and both Python architecture and worktree secrets
  scripts run directly (make unavailable without Xcode tools). Local Chrome
  verified the previous 2s loop, leftward slide and reduced-motion selection.
  The 2.5s interval is covered by the updated fake-timer tests.
  Current featured IDs in services/catalog.py are40586/41349/40830 (adidas EVO SL,
  ASICS Novablast6, Saucony Endorphin Speed5). Nike Pegasus41/40390 was removed from
  featured selection at the user's request; it remains in the catalog with its assets.
  December13 orbit quality: rebuilt the three featured GLBs from existing reference
  photos. A fixed surface texture keeps side markings coherent throughout rotation;
  the angled photo contributes near the toe and the EVO SL overhead image provides
  central detail. orbit.ts enables anisotropic texture filtering when supported.
  Rebuild individual GLBs with scripts/studio/build_models.py --model-only ID.
  These are photo-based approximations, with residual distortion at steep angles.
  Homepage comparison follows the first2 featured items (now EVO SL/Novablast6).
  December13: its feature CTA is now رفتن به بخش مقایسه and links to /compare,
  which opens /compare/select without injecting those preview IDs. Existing user
  picks remain available through the normal picker; preview photos/metrics stay.
  Homepage quick-start now includes all8 main uses: the existing running/walking/
  sneakers/training row followed by basketball/tennis/hiking-shoes/hiking-boots,
  reusing the catalog sport icons and live taxonomy labels. Existing four-column
  grid gives two desktop/tablet rows; mobile retains two columns. Desktop model
  search uses align-self:end to align its bottom with the second category row;
  tablet/mobile keep search below the categories.
  All original model/color assets and product-page anatomy remain intact.
  Recovery/implementation details: docs/home-studio-refresh-2026-12-07.md.
- December8 UI polish: ProductGallery now uses selected color/SKU + compact preview
  and a full native color dialog/bottom sheet with selected checks, focus wrapping/
  restoration and exact URL/photo updates. Detail mobile heading precedes gallery;
  metrics/store/compare actions follow. Compare has a mobile two-column fit and a
  synchronized page-sticky name strip below the observed header, plus wide-table
  hint/RTL edges. ComparisonPhoto reuses only exact mapped featured cutouts; other
  selected colors keep their photos. Hero has distinct rotation/model controls,
  short visible names/44px targets, gentle halo and reserved loading geometry.
  Finder modes compact after selection; advisor heading focuses/scrolls after its
  initial layout without opening the mobile keyboard. Existing chat/state/API logic
  stays intact. Shared Manrope model names and plain filter help live in ui-polish.css,
  ProductGallery/ComparisonPhoto/FeaturedShowcase, Detail/Compare/Finder and finder
  components. No new dependency, asset, data/schema or AI-engine change.
  Recovery and scoped validation: docs/ui-polish-2026-12-08.md.
- Shoe-photo orientation now targets left-facing toes, based on724left/443right
  among1167 main catalog photos. All3845 colorway URLs and29 existing studio/cutouts
  were reviewed too:4258 distinct sources total,2248 need mirroring. URL-specific
  FNV64 fingerprints in lib/imageOrientation.json/ts annotate ProductImage, featured
  posters/thumbs and OrbitStage canvas; CSS scale reverses pixels only. 3D yaw/tilt
  compensate for the mirrored display. Source files/URLs, DB and embeddings remain
  unchanged; charts/labels/SVG anatomy and unknown sources are not guessed/flipped.
  Different colorways/views can face differently; never flip by whole brand/model.
  A separate Vite data chunk keeps main JS below500kB; no new dependencies. Update
  exact-source metadata after reviewing future photo changes. Scope/provenance/tests:
  docs/image-orientation-2026-12-08.md; private audit .local/image-direction-20261208/.
- No secrets/raw datasets/.env/.local/backups/visitor identifiers in Git or docs.
  Do not read private credentials to fill documentation. No global memory/config edits.

## Git and collaboration

- December20 publication: user explicitly authorizes committing and normally pushing
  the completed advisor monetary-limit repair, source-maintenance implementation,
  regression tests and their documentation/memory on the existing design branch.
  Fresh fetch confirms0/0 at e69988d; index initially empty. Reviewed15 owned paths;
  unrelated generated_images/ remains untracked. Source snapshots, database, backups,
  credentials, local schedules/state and private receipts are excluded from Git.
  Fresh20 focused regression/scheduler/client tests pass0.27s; architecture0violations
  (5named historical exceptions), worktree secrets, eval-reference and whitespace pass.
  Prior924backend/74frontend/208free and537listing HTTP checks remain dated evidence;
  no new full live quality, remote CI or deployment claim. Existing author/co-author
  attribution retained from Git; canonical/backup refs unchanged. Normal push published
  implementation aff8ec345f1be627509fa39180f03670c7aaeb62; independent ls-remote confirmed
  that exact remote SHA. This memory-only closure records the verified implementation
  publication; its own SHA is in Git history. No future automatic publication permission.

- December17 publication: user explicitly authorized all completed database,
  business/pilot/analytics and final verification changes since6414aef. Fresh fetch
  confirmed0/0 and empty index on design/ui-polish-20261208-040055. Normal push
  published implementation b6e85ec97037c0b494499420faa98c9e121f539e (86 reviewed files);
  independent ls-remote and post-push fetch confirmed matching SHA and0/0. Existing
  primary/co-author attribution preserved from Git. generated_images/ remains
  unrelated/untracked; raw databases, backups, weights, credentials and private
  receipts were excluded. Fresh architecture/worktree+staged secrets/eval-reference/
  whitespace checks pass; backend code matches verified208-case full contract run.
  Prior904backend/74frontend/195browser checks remain implementation evidence, not
  rerun for publication. Transfer guide now has direct Python commands and matching
  source/destination checkout requirement. Fresh39.06MiB private35-table backup and
  archive verification are recorded in the database section below. No target restore,
  remote CI success, deployment or new live-model quality claimed. This memory-only
  closure records verified implementation publication; its SHA is in Git history.
  Authorization covers this completed batch/closure, not future automatic pushes.

- December13 publication follow-up: user now explicitly authorizes committing and
  pushing the completed six-fix and compound-refinement batches, superseding their
  earlier local-only limit below. Fresh fetch confirms0/0 at611b8ef on
  design/ui-polish-20261208-040055; index initially empty. Reviewed44 source/test/
  eval/memory paths; no private artifacts included. Fresh architecture, worktree
  credential and whitespace checks pass; prior implementation tests/eval evidence
  below is retained, not a new live-model run. Preserve established attribution,
  canonical/backup refs and local data/vectors; no deployment or future automatic
  publication permission. Verify resulting remote SHA after the normal push.

- December13 six-fix request is explicitly LOCAL/UNCOMMITTED: no commit/push/deploy.
  Starts from611b8ef with a clean index/tree and fresh upstream0/0. Recoverable tracked
  source checkpoint is .local/six-fixes-20261213/source-checkpoint.tar.gz; no secrets or
  private dataset included. Final publication requires a separate user instruction.

- Orbit-quality publication: user explicitly authorized committing/pushing the
  completed six-file GLB/builder/renderer/memory batch on the existing design branch.
  Fresh fetch confirms0/0 at a30ba38; index initially empty and only owned edits
  present. Preserve established primary/co-author attribution and backup refs.

- Current home-activity follow-up starts from published17c29f7, fresh fetch0/0 and
  clean worktree/index. User requested four more homepage category links and then
  lower search placement. User now explicitly authorized committing and normally
  pushing this completed four-file batch on the existing design branch. Preserve
  canonical/backup refs and established primary/co-author attribution; no future
  publication permission. Owned paths: Home.tsx, home-studio.css, intro.spec.ts, MEMORY.

- Current home-comparison entry follow-up starts from published319e2cc, fresh fetch0/0
  and clean worktree/index. The user subsequently authorized committing and normally
  pushing this completed CTA/test/memory batch on the existing design branch. Fresh
  publication preflight confirms0/0 at319e2cc; preserve canonical/backup refs and
  established primary/co-author attribution. No future publication permission.
  Task-owned paths: HomeComparison.tsx, intro.spec.ts, MEMORY.

- December13 publication: user explicitly authorized pushing all completed commits.
  Fresh preflight confirmed4ahead/0behind the design upstream702aeb8, clean worktree/
  index and no other unpublished branch commits. Normal push published a48bec6,
  d34278d,038436a,6ab3a82 to design/ui-polish-20261208-040055. Fresh fetch0/0 and an
  independent ls-remote confirmed implementation SHA6ab3a82a0560fb861819d78f410735b7341b7fe1.
  This memory-only publication closure follows that implementation checkpoint; current
  closure SHA/attribution are in Git history. Canonical and backup refs stay unchanged.
  Fresh architecture/worktree-secrets/whitespace checks passed; all108 changed blobs
  across the4 outgoing commits also passed the credential/private-artifact scanner.
  Prior820backend/61front/24scoped-browser/182free-contract results remain dated
  implementation evidence, not rerun for publication. No paid call, runtime/data/
  vector edit, raw dataset/private receipt upload, deployment or CI-success claim.
  Authorization covers this completed batch and its memory closure only, not future
  automatic commits/pushes. Preserve established primary/co-author attribution.
- Root: /Users/parsaalikhani/Desktop/AI Product Engineer. Repository:
  https://github.com/am-ma-karami/torob-sneakers-technical-project.
- UI polish447dd76 and publication closure9054ee1 were normally/atomically pushed
  to design/ui-polish-20261208-040055; backup/ui-before-polish-20261208-040055 was
  pushed at58376af. Independent remote SHA checks confirmed both and canonical58376af;
  tracking0/0 and clean worktree/index. Current image-orientation task started with
  fresh fetch0/0 at9054ee1 and no unrelated edits/staging. The user's subsequent
  request explicitly authorizes committing and normally pushing the completed
  image-orientation source/tests/docs on this design branch. Publication preflight
  freshly confirmed0/0 at9054ee1 and empty staging; reviewed only task-owned files.
  Include memory/docs in the implementation commit with established attribution;
  verify the resulting remote SHA after push. Canonical and backup refs remain
  outside this update. Fresh publication checks cover architecture, worktree/staged
  secrets and whitespace; prior51-unit/66-browser/build evidence was retained,
  not rerun for publication. This authorization covers this completed batch only.
  Preserve both refs and
  the independent initial616-file/100-public-asset archive/checkpoint under
  .local/ui-polish-20261208-040055/. Exact baseline/digest and safe switch instructions
  remain in docs/ui-polish-2026-12-08.md. No deployment or automatic future push.
- Prior December8 security/verification/publication commits eccb401/622d1c9/58376af
  were normally pushed and independently verified on the canonical branch before
  this task. Previous palette/featured removal56a648c and accepted homepage0659be1
  remain in history. Those publication permissions cover their completed batches;
  they do not authorize this or future automatic pushes. Recover exact established
  primary/co-author attribution from public Git for each authorized commit.
- Canonical/default remote branch: feat/volumetric-shoe-intro with matching origin
  upstream; this UI task uses the separate local design branch above. User accepted
  the charcoal/mint homepage as the main version on December7
  and explicitly authorized this publication, superseding the earlier local-only limit.
  Fast-forward92b1e6a→0659be1 preserved implementation history/attribution. Normal atomic
  push published the default branch and design/home-refresh-20261207-115503 at0659be1,
  plus backup/home-before-redesign-20261207-115503 at92b1e6a. Fresh fetch verified identical
  full local/remote SHAs for all3 refs,0/0 and clean worktree/staging. GitHub HEAD was
  independently verified to target feat/volumetric-shoe-intro; no default-setting change.
  The December7 design snapshot remains historical; the current UI checkout is above. Backup commit:92b1e6a5c530b8b4fec5506cbe0be4f091f63d4d, including the latest
  anatomy-card removal;610 source/config/asset files matched its independent archive.
  Recovery commands/digest are in the design report. No force/reset/clean/history rewrite.
  Publication-only checks: architecture, worktree/staged secrets and whitespace passed;
  the earlier48-unit/27-browser/build results below were retained, not rerun here.
  No paid call, runtime/UI edit, production deployment or private-data publication.
  This documentation/memory closure records the accepted default and verified push;
  remote CI/deployment remain unverified. Authorization is limited to this batch, not
  automatic future commits/pushes. Recover author/co-author from Git for each delivery.

- Published observability commits dc2bb1c/102d4b7 and documentation5720f55 are in
  public Git history. Recover exact established primary author and Co-authored-by
  metadata there when a commit is authorized; never invent identities/global config.
- **No automatic commit/push for future tasks.** On2026-12-07 the user explicitly
  authorized committing/pushing all pending project work through the commerce delivery.
  Published implementation78affb8 includes advisor/evals, security, source-quality/data
  reporting, buying evidence/UI, current docs and memory. Normal push from5720f55;
  fresh fetch verified identical full local/upstream SHA,0/0, clean worktree/staging.
  Primary author and Co-authored-by were recovered exactly from existing Git history.
  Fresh architecture/worktree+staged credential/whitespace checks passed. The full
  tests recorded below were already run on the completed delivery tree, not rerun
  for this publication-only task. This memory closure changes no runtime or gold.
  Remote CI, full live-model quality and deployment remain unverified. Raw datasets,
  .env, .local, private receipts and actual DB contents were not published; dated
  delivery receipts retain their original pre-publication status. This authorization
  covers only the completed batch/closure, not future automatic publication.
- The user separately authorized commit/push of the December7 homepage-card removal.
  Fresh task-start fetch confirmed0/0 at5f49433; worktree/staging initially clean.
  Publication is limited to Home.tsx, theme.css and this memory update; retain exact
  established primary author/co-author from Git. No other work or deployment authorized.
- Preserve all valid collaborator edits. Never force-push, hard-reset, rewrite history
  or discard staging. Merge memory against actual source, not blindly one side.

## Focused file map

All short paths below are relative to backend/app/ unless prefixed otherwise.

| Area | Read / implementation |
| --- | --- |
| Public clone-ready demo | README.md, docs/public-demo.md, importers/public_demo.py, scripts/demo.py, compose.demo.yaml |
| Onboarding/setup/DoD | docs/index.md, docs/setup.md, docs/development-harness.md, root AGENTS.md/Makefile |
| HTTP/security | main.py, core/{config,security,admin_auth,ai_security}.py, repositories/runtime_security.py; docs/http-security.md |
| Search/intent/ranking | services/{recommendations,search_intent,intent_evidence,search_query,recommendation_scoring,model_policy}.py; repositories/recommendations.py |
| Conversation/context/memory | services/{advisor,advisor_graph,advisor_guidance,advisor_tools,advisor_shopping,advisor_followup,advisor_references,advisor_memory,rag_context,rag_generation,requirement_changes}.py; schemas/{advisor_state,rag,search}.py |
| Embeddings | embeddings/{spec,documents,clip,images,text}.py; models/embeddings.py, repositories/embeddings.py; docs/embeddings.md |
| Commerce/data | models/catalog.py; importers/{store_links,domestic_crawls,offer_quality,quality_pages,refresh_stores,snapshot_parser}.py; services/{offers,offer_quality,price_comparison,dataset_quality}.py; core/retailer_evidence.py; repositories/dataset_evidence.py |
| Data/AI engineering | docs/ai-data-engineering.md; frontend/src/components/admin/DatasetQuality.tsx; admin?section=dataset; make dataset-quality |
| Eval | evaluations/{dataset,schema,contracts,targets,semantic_refinement,oracles,grading,runner,costs}.py; content/evals/shoe-v6.9.json; docs/llmops-evaluations.md |
| Observability | core/observability.py, services/observability*.py; frontend/src/components/admin/Observability*.tsx; docs/agent-observability.md |
| UI | frontend/src/{App.tsx,pages,components,lib}; docs/{design-system,finder-experience}.md |
| Sources/coverage | docs/{data-contract,store-links,domestic-crawls,offer-quality,commerce-data-2026-12-07}.md |

## Dataset and provenance

Historical full private-edition corpus: **1167 shoes,27048 measurements,3845 variants,13134 offers**.
This public branch ships all models/measurements/variants but3423clean-URL offers and
E5 text vectors only; use demo/manifest.json and README for its exact scope.
ShoeStoreLinks contributes8310 links:932 Iranian/7378 foreign.379 models have an
approved domestic URL;788 have none. All1167 have a historical foreign link.
December8 approved refresh adds85 actual observations/60models:65 models at that checkpoint
had eligible fresh domestic buying evidence,18090 price observations/671 quality rows;
15 ambiguous captures untouched. Historical December7 counts below are not current.
December7 refresh selected30 existing models/69 Iranian listings:66 captures/3 errors,
45 existing offers refreshed across26 models;21 models have fresh reviewed in-stock
positive domestic prices. The same-day baseline was0; December5's32 is historical,
not current availability.45 scoped seller-evidence captures include unknowns.
9 existing offers were quarantined (7 uncertain domestic fulfillment,2 edition
mismatches): current price unknown/stock unknown/expired/review required, history kept.
Two existing foreign observations refreshed and3 reviewed EVO SL foreign offers added;
3 store domains/4 observations now enable3 domestic EVO SL comparisons. No new Iranian
links/models approved; all13127 old offer keys/observations preserved. No vector writes,
dependencies or migrations; head011. Current report: docs/commerce-data-2026-12-07.md/json.

- Original13 private dataset files are ignored. Canonical importer reads shoes-ui.json,
  visualization-data.json and source-records.jsonl from DATA_DIR. Initialization hashes
  and provenance: docs/dataset-verification.json. Never reimport to restart servers.
- RunRepeat, ShoeGeometry and SoleHunt lab/manufacturer/photo provenance stay distinct.
  Missing values, sample-size/method limitations and attribution must survive display.
- Retailer URLs use the operator-managed exact-host registry in core/commerce.py and
  content/store-retailers.json. Incoming rows/model text cannot register their own host.
- Explicit SourceProduct mappings own canonical IDs/variants. Partial/dirty refreshes
  cannot retire absent offers; older observations cannot overwrite newer ones.
  Idempotent immutable observations and source-owned import boundaries remain.
- Reviewed domestic crawl subset:641 approved listings from five stores; Allsport6727
  extra rows remain pending independent exact-identity/authenticity review. Do not
  auto-approve aliases, new generations, children, GTX, prices/ranges or replicas.
- Last domestic expansion added52 reviewed links/28 previously uncovered models;
  all prior13075 fingerprints preserved. Source capture notes/backup stay private.
  This is historical research, not continuous stock monitoring. Do not bypass source
  access/rate limits or count a failed fetch as evidence that no product exists.
- Prices: IRT=toman, IRR/10=toman; foreign conversions use free-market FX with source,
  timestamp/staleness. MSRP is historical reference, never a current store price.
  Size conversion is not size inventory; model links are not exact color/size stock.
- December12 quality evidence: services/quality_summary.py + repository batched
  latest evidence query attach current Iranian listing categories to catalog/featured/
  finder/search/advisor/compare summaries. Multiple types stay separate; stale (>7d),
  unknown, conflicting or mismatched evidence cannot become a current category.
  Independent authentication is always unverified. Current compact follow-up removes
  the quality panel before the photo; ShoeCard puts the short line after specs and
  StoreOffers shows it beside buying information. Seller/type attribution shares font
  and weight; generic unknown warnings stay off primary cards. A batched price-signal
  fallback uses the existing fresh3-domain/FX comparator only when no seller category
  exists. No category/country is inferred from that signal. OfferQualityPreview keeps
  store rows short while pages/QualityEvidence.tsx serves full quote/source/date,
  price/FX and explicit-click deterministic context at /shoes/:slug/evidence (noindex, real404). Market,
  page and offer anchor are retained; returning restores #stores. Compare's empty
  color option is now انتخاب رنگ, with44px/nowrap native control. OfferQuality
  separates seller quote/source/date and statistical price evidence. The price-context
  endpoint now computes deterministically with no provider call, unknown authenticity,
  observed_price_context_v1 basis and model=null. UI labels describe statistics.
  Historical advisor snapshots are copied then enriched for display, not rewritten.
  No new dependency/schema/migration, ranking/identity/vector/model-role change.
  All928 domestic URLs were audited:878 fetched,6 unreachable,44 source-protected
  skips.704 observations/271models admitted after rollback dry-run:231 unchanged
  previously reviewed text/URL,293 exact mapped-title product-widget declarations,
  180 exact-title conservative unknowns.291 of the704 remain unknown.174 fetched
  items still need identity/statement review;50 unfetched stay unreviewed.
  Quality history671→1375,158models now have current seller declarations (413
  original-claimed listings);1009 models remain unknown. At that earlier checkpoint, no newly admitted master/
  high-copy evidence; the replica follow-up below supersedes that coverage gap.788 domestic
  link gaps persist. All13130 offer payloads/price/stock/times matched their original
  fingerprint; counts1167shoes/27048metrics/3845variants/3501vectors unchanged. These
  captures do not refresh buying prices/inventory. Raw captures/review manifests stay
  private in .local/quality-evidence-20261212/. Receipt: docs/quality-evidence-2026-12-12.md/json.
- Current replica evidence follow-up: five append-only seller observations admitted
  after rollback dry-run:4 new Pelaza master listings across V2K Run40044/Jordan1Low37453
  and1 existing Noorafit Nimbus2539530 high-copy declaration; all claim Vietnam origin.
  Observations1375→1380, offers13130→13134, source mappings6635→6639. All old offer
  payload fingerprints and source mappings unchanged; canonical/metric/variant/vector
  counts retained. New master links have active purchasable variations and matching
  scoped IRR/visible-toman prices, through the existing explicit reviewed-replica
  admission path. Source color/edition retained, canonical size/color mapping unknown.
  Full description/attribute scan of878 prior captures found the missed high-copy
  statement;32fresh primary pages reviewed,4master+1copy admitted,2out-of-stock and
  9unresolved-model master candidates excluded. No all-source/current-stock claim.
  ProductFacts now reads scoped full WooCommerce descriptions and Bakala attributes;
  seller-quality-v2 recognizes explicit Vietnamese/Chinese replica adjective claims.
  Related/footer/script claims and Court Master model names remain excluded. Source
  text/capture hashes and rollback/apply receipts stay .local/replica-quality-20261212/.
  Automatic free PriceComparison.quality_hypothesis adds an uncalibrated possible_replica
  label only after unchanged comparator admission and ratio<0.5. Seller claims, price
  hypothesis and independent authentication remain separate; no master/high-copy grade,
  country, numeric probability or original certification inferred. Price-only
  abstention is deterministic as of December13, with zero inference calls. Newly admitted models lack3fresh eligible foreign refs;
  do not manufacture a live price hypothesis. No dependency/migration/vector/prompt/
  graph/ranking change. Report: docs/replica-evidence-2026-12-12.md.
- Current card-navigation/source-quality follow-up: ShoeCard's one native upper link
  covers photograph/metadata/measurements/padding to the divider; compare remains a
  sibling button. Below the divider only شواهد کیفیت links; prices are static. All
  compact evidence links use this label. Foreign offers get separate source_quality
  estimates via services/source_quality.py and the offers repository/presenter/schema;
  seven manually reviewed exact-host profiles use canonical-brand matching or the
  merchant's explicit authenticity policy. Original is always labelled احتمالی and
  unverified, never a product seller statement or a model-wide classification.
  Existing URL/explicit-destination guards, no marketplace/opaque redirect inference,
  90-day source review expiry (2027-03-12 inclusive), seller priority and unknown
  country/confidence are retained. The source/date/methodology link is on the evidence
  page. No paid call, runtime fetch, migration/dependency/data/vector/import change.
  Read-only snapshot coverage:232/7378 foreign offers across223models (16official,
  216policy);7146 lack source evidence. Do not equate these counts with authenticity
  accuracy or current availability. Details: docs/card-navigation-quality-2026-12-12.md.
- Quality migration011: original/master/high-copy/country are reviewed product-level
  seller statements, not independent certificates. Conflicting/unknown states remain.
  Automatic price context is shown beside every seller declaration. Explicit-click price context uses the existing comparator and zero AI calls, including for declared listings;
  unavailable/stale price/FX prevents billing. Price/photo/brand nationality cannot
  establish authenticity or manufacturing country.
  price_comparison.py v2 requires >=3 normalized store domains (duplicate feeds do not
  add sources), fresh reviewed same-model/variant in-stock observations and FX;
  retailer medians/MAD reject dispersion. Explicit color/manufacturer-SKU conflicts
  are excluded; arbitrary source SKU is not manufacturer evidence. Missing exact
  variant/size/color proof stays model-level and visible. Dated accepted source URLs,
  amounts/currencies/times and FX appear in OfferQuality. Only controlled numeric
  context enters optional paid inference, never seller HTML/URLs. Historical MSRP
  cannot fund inference. Thresholds0.5/1.5 are uncalibrated discrepancy signals, never
  measured quality probabilities. No trained master/high-copy classifier is claimed.
- refresh_stores.py defaults dry-run/new private .local output, reviewed existing
  identities only; exact-byte/hash captures avoid CRLF corruption. Scoped JSON-LD
  parser rejects unrelated offers/ranges/units/ambiguous variants; no invented size
  system/stock. Changed titles require operator-reviewed exact hash. Inventory inside
  Iran needs separate proof; uncertain import-fulfillment source is not auto-refreshed.
  Bounded source fetch runs before writes; savepoints/partial refresh/history preserved.
  make refresh-store-prices supports due-only/market/retailer/cohort and explicit apply.
- Buying cards default sort=buying (SQL fresh reviewed in-stock positive prices with
  usable FX first, then toman); pure-price sorts remain. No shoe ranking/Match Score
  change. Source reference diversity/identity and stale-first bugs have reproductions.
- StoreOffers shows an honest no-domestic card and real foreign links/statuses.
  Never create a fake seller, fake price or fabricated out-of-stock record.

## Retrieval, multimodal roles and context

- Stored vectors:2334 independent512D CLIP image/spec vectors,1167 independent384D E5
  text vectors. Pinned descriptors/revisions/recipes live in embeddings/spec.py/text.py.
  CLIP=openai/clip-vit-base-patch32; E5=intfloat/multilingual-e5-small. No new ANN/index,
  re-embedding or vector replacement was done. Counts alone do not prove fresh photos.
- SQL filters first; exact measurement eligibility requires matching units/provenance.
  Query-aware weights: technical text1/image0, visual text.25/image.75, general.8/.2.
  E5 owns semantic text when fresh; CLIP handles appearance and per-product text fallback.
  Partial E5 coverage now retains fresh CLIP text for missing products. Different vector
  spaces are never averaged; bounded channel scores combine only after retrieval.
  New model_policy metadata and retrieval_channel events expose actual coverage.
- Ranking coefficients and Match Score formulas unchanged. Controlled missing-E5 repair
  restores10.5 ranking points for CLIP similarity.7 while Match Score stays unchanged;
  this is a fixture measurement, not human relevance improvement or score calibration.
- Match Score is evidence-based preference alignment, not fit probability. Missing
  criteria reduce coverage; no score is manufactured where preferences are absent.
- Context is identity/attribute scoped (up to9 products/6 attributes), with exact evidence
  IDs/values/units/allowed wordings/source hashes and mandatory limitations. No full
  transcript, raw archive or embeddings enter the language prompt. Generation failures
  preserve cards. Numeric/compare/store answers render locally without a provider call.
- New stores attribute retrieves only selected products' Iranian source summaries:
  link count, valid snapshot count, minimum dated IRT/IRR price, seller-claim counts,
  unknown/stale data and purchase caveats. Source hashes are checked before reuse.
  Claims do not certify live stock, size, color, quality or country from price/photo.

## Conversation memory and delivery

- AdvisorState schema3 validates current/previous snapshots, references/order, pending
  changes/follow-up, unanswered questions and comparison targets. Max24 turns/32 display
  messages;24h ownership cookie. No model-generated transcript summary is authoritative.
- Hard constraints survive refinements; soft changes are field-local. Explicit removals
  validate their own clause; incompatible intervals require user resolution. Preserve
  unrelated requirements and owner/version/digest/idempotency/90s turn-lease checks.
- Explicit ordinals/names resolve against server-owned current/previous lists; ambiguous
  mixed scopes clarify. Explicit new attributes now override a pending old question;
  ordinal-only replies inherit that pending question. Legacy null historical requirements
  use unknown/empty historical intent, never current filters, and show a limitation.
- Result-requirement snapshots remain separate from current needs. Historical ranking
  and current specs cannot corroborate contradictory weights or invented old scores.
- Initial interpretation and refinements use shared validated LangChain structures.
  Size42 can be preserved as unverified purchasing need; strict stock/medical/budget
  requirements cannot be silently assumed. Mandatory numeric price asks offer explicit
  consent to continue without a price filter. Qualitative cheap is a semantic shopping
  preference; long life maps to sourced durability, never a lifetime guarantee. Daily
  style stays semantic, not a measured metric.
- HTTP sessions now enable guided discovery: automatic candidate search once usable,
  max3 clarification questions (not a guarantee that every unsupported need is solvable).
  On exhaustion unknown needs remain visible; only missing activity can yield broad
  suggestions. Literal fallback uses positive source spans, never rejected model fields.
  Unambiguous Persian "برای ..." activity omissions recover locally; negative, preferred
  and mixed-use contrasts remain protected. No extra fake user confirmation bubble.
- Native CatalogSearchTool is a single read-only planning schema through shared LangChain
  function calling; server-owned graph executes SQL/retrieval/evidence/ranking. Request-local
  tool scope does not leak. Actual Metis rejected gpt-6-luna functions+reasoning low;
  native planning alone uses reasoning none, all other purposes retain low. No new SDK.
- Advisor cards show fresh domestic minima or explicit price unknown. Affordable requests
  use price/Match Score Pareto order within the retrieved9; all IDs and scores preserved,
  no claim of cheapest whole market. Canonical durability cannot certify a replica.
- Frontend optimistic user bubble appears immediately; pending assistant/typing state
  and paced reveal follow. User right/advisor left, internal scrolling works, drafts
  survive422/503. Deferred explanations are owner-bound, cache-only once complete;
  terminal/uncertain operations never automatically rebill, late leases cannot publish.

## Admin, privacy, security and operations

- Admin sections: store traffic, AI evals, observability and **dataset quality**.
  /api/admin/dataset requires authentication, no-store, read-only/no paid calls.
  It reports actual populations/refresh priorities/missing examples/model roles; UI
  caches30s with explicit refresh, RTL/Latin digits and accessible mobile tables. New
  catalog_health reports7 measurement types by units/origin/column agreement, overlapping
  category coverage and20 source-refresh/research priorities; unknowns are not zeros.
- Admin creation is local CLI app.admin; private generated credentials file must not
  be printed/committed. No public registration. PBKDF2-600k, hashed revocable12h opaque
  sessions, HttpOnly/SameSite Strict, configured Origin+CSRF and persistent throttles.
- Views:50% row visibility for1s; unique browser per shoe/source retailer/date window,
  not daily-sum people. Click implies view, not purchase. DNT/GPC/admin/prefetch excluded.
  Only hashed random browser identifiers; tracking failure must not block safe redirects.
- Configured Origin/Host trust, authenticated proxy IP resolution,16KiB/10s/1024-event
  request bounds, error-safe security headers and untrusted text/credential guards stay.
  Uvicorn ignores generic forwarded headers. Nginx nested headers share an explicit policy.
- Production requires HTTPS origins/secure cookies/private hash+proxy secrets and a
  DML-only non-owner/non-elevated runtime DB role. Local dev role was found superuser
  and was NOT changed. Compose requires RUNTIME_DATABASE_URL; migration identity is
  separate/unset before Uvicorn. Docker/frontend drop capabilities/no-new-privileges.
  Real Docker/Nginx/TLS/firewall/restore/capacity checks remain unverified.
- December8 hardening: Settings accepts only development/production, positive bounded
  HTTP rate and distinct production hash/proxy secrets. Runtime-role guard also rejects
  REPLICATION/elevated membership. core/security.py rejects duplicate singleton authority/
  session/framing headers, >128 headers/>32KiB header bytes, nondecimal/mismatched body
  lengths, and stops on disconnect; repeatable headers and ordinary clients still work.
  core/outbound.py bounds raw/decompressed gzip/deflate source bodies before parsers;
  FX uses20s total async timeout; HTML/images use cooperative30s/45s budgets plus12s/15s
  socket timeouts. Avoid minimum-size chunk buffering; no environment proxy inheritance.
  Sync deadlines may overrun a blocked socket/DNS; retailer DNS preflight is not a
  complete rebinding/egress defense. Image paths validate decoded product scope and
  restrict JPEG/PNG/WebP; scheduled skip-locked cleanup includes expired admin sessions
  and15m throttle windows, preserving active counters. No main DB setup writes/grants.
  Full scope/evidence/production limits: docs/backend-security-2026-12-08.md.
- Optional embedding lock now pins Pillow13.0.0/Transformers5.10.4/Hub1.33.0 and5 CLI
  transitive packages to patch confirmed advisories.5.10.0 was yanked and not installed.
  CLIP uses explicit unchanged BOS/chunk/EOS and projected pooler_output on Transformers5;
  original E5 tokenizer/recipes/revisions/model keys remain. New dependencies were first
  tested in a separate environment, then installed in .venv; pip check passes. Stored
  vectors/model assets were not rewritten; the live API was restarted with normal prior
  worker/FX settings and ready1167. This is local runtime verification, not deployment.
- AI admission: atomic PostgreSQL12/min/peer,100/day/peer,2000/day/global defaults;
  max4 calls/operation,2 provider slots/worker,15s timeout, bounded prompts/output,
  no automatic retry/tracing. Evaluation defaults30/min200/day plus global budget.
  User has authorized the existing paid worker, not unlimited future evaluations.
- Agent observability: migration010, bounded private nested spans/links/stages,
  version-isolated9 KPIs and67 manually authored metric contracts. No raw text,
  prompts, vectors, cookies or peer addresses. Token usage/cost unknown stays unknown;
  estimated public-tariff cost is not actual wallet debit. No LangSmith/Langfuse enabled.

## Evaluations and fresh evidence

December13 six fixes (current local implementation):
- 9248 Persian phrase entries screened for reported footwear-terminology defects;
  67 source-verified corrections and1 explicit untranslated-review flag in reviews-fa
  and review-overrides-fa. Megablast originals verified in read-only product records.
  Translation runtime reads these files; English canonical prose/hashes/vectors stay.
  Private per-phrase recovery record retained; no main catalog update/reimport needed.
- Shared.ProductImage resets error state by candidate identity, deduplicates/bounds
  existing same-model fallbacks and labels general-model recovery. ShoeCard and
  unselected-color ComparisonPhoto use it; explicit variants never get general fallback.
  All6 reported primary/general URLs returned200; transient original outage unproven.
- Compare shows geometry then fit before general information, with a separate collapsed
  review group. Existing native keyboard controls/sticky/variant/difference logic kept.
- Advisor errors expose running/failed/uncertain recovery plus current owner state.
  Admission tracking distinguishes a pre-provider failure from a potentially charged
  outcome; graph-completed storage failures are conservatively uncertain. Same-ID
  reconciliation never reruns a failed/running operation. Explicit fresh attempts are
  offered only after non-admission; drafts/results retained and changed versions checked.
- Initial typed semantic_preferences fixed separated wishes but missed compound clauses;
  the compound refinement follow-up below supersedes that incomplete implementation.
- Price-only estimate no longer calls/discards PriceProposal. Existing comparator owns
  admission and evidence; response is deterministic unknown with model=null and versioned
  basis. Seller declarations/source estimates/price signals remain separate.
Verification receipts/logs are .local/six-fixes-20261213. 65 frontend tests pass;
192 offline contracts pass with0provider calls; scoped semantic/reliability52pass before
final downstream/admission tests. Browser1440/390 verifies actual running/250g journey,
three forced image recoveries, Megablast detail/compare translations,2/3/4 comparisons,
keyboard/overflow, plus8 fake recovery/lost-response scenarios. Earlier full backend
runs found corrected errors and one stopped when disk filled, crashing local PG55432.
PG recovered normally after own backup compression/restart; no restore/reset occurred.
Final complete backend run831/831 passed in89.57s; the following evidence-only
removal adjustment plus one new regression passed56 focused RAG/reliability/semantic
checks. Frontend65/65 passed. Final lint/typecheck/build, architecture/secrets/whitespace
pass; pre-existing626.59kB orbit chunk warning retained. Temporary8001/5174 servers
and the exact recorded browser schema cleaned. PostgreSQL55432 retained running.
Disk remains low (~250MB); no unrelated cache/backups were deleted. No paid model
calls, live quality claim, commit, push or deployment. All pending work is local.

December13 compound semantic refinement (current local follow-up):
- Reproduced through real refine_search: affordable minimalist walking shoes preferably
  Nike + chunky appearance retained contradictory minimalist inside context. All4 existing
  v6.8 semantic evals passed before editing, confirming a coverage gap.
- services/semantic_preferences.py now separates recognized spans into bounded validated
  v2 wishes, preserves independent residual context and reconciles lazy legacy context/
  typed duplicates. Explicit cleared/negated dimensions prevent resurrection; ambiguous
  residual meaning uses bounded unresolved state and existing clarification/consent.
  schemas/search.py, advisor_followup.py, advisor_graph.py and requirement_changes.py
  use this state for patch/merge/render/refine. Mandatory SQL brand and exclusive numeric
  bounds stay separate; historical snapshots keep original meaning. Recommend and shopping
  receive only canonical active wishes, without re-appending raw removal messages.
- New evaluations/semantic_refinement.py runs real nodes through request-local downstream
  ports, avoiding global patches in admin evals.13 independently authored known regressions
  check all active surfaces, exact constraints/history and downstream agreement/abstention;
  corruption controls verify judges reject stale wishes and changed bounds/history.
- Fresh checks:29 new compound regressions;192 related backend tests and19 additional
  guidance/recovery tests passed; final focused35/35 passed after formatting. Frontend65/65,
  make lint (ruff/mypy133 files/ESLint/TypeScript), architecture, secrets and diff-check pass.
  Final isolated make eval-offline: v6.9,205/205 pass,0 failures,gate PASS,0 provider calls,
  0 tokens,$0. Initial gate found3 no-op guidance regressions; implementation fixed and
  entire gate rerun. No paid/live accuracy claim;112 live cases were not executed here.
- Receipt/source checkpoint: .local/semantic-compound-20261213/. Exact temporary schema
  created/dropped by runner; main catalog/vectors untouched. No dependencies/migrations.
  Previous six-fix edits and empty staging preserved; no commit/push/deploy. Unknown legacy
  phrases conservatively need clarification, not universal parsing. Disk remains low
  (~158MB); avoid unnecessary artifacts. Next live quality check needs a new explicit budget.

December13 orbit quality: frontend lint, TypeScript/Vite build, architecture,
credential scan and whitespace checks passed. Compared before/after captures at
eight angles per model and inspected all three comparisons. Local Chromium landing
checks at1440/390 with a featured API fixture passed selection, keyboard rotation,
reset and reduced-motion fallback for each model, plus desktop drag. Three GLBs
shrank from3.70 MB to2.71 MB total; existing Vite chunk-size warning remains.
No live API, database or provider calls ran. Fresh publication fetch showed0/0 at
a30ba38. Architecture/secrets/whitespace checks are repeated for publication;
the visual and frontend results above belong to the completed implementation.

December13 eight home categories: frontend lint/TypeScript/Vite build and architecture/
worktree secrets/whitespace pass. Scoped intro route3/3/10.1s passes across desktop/
tablet/mobile;8 links and four new destinations checked, desktop/tablet two4-item
rows verified. Actual1440/390 screenshots inspected:8links, no horizontal overflow.
The category expansion added no CSS; the following search adjustment adds only
align-self:end. No dependency, backend, data or paid inference; unit/eval suites not rerun
for this small UI link-list expansion. Owned temporary servers/schema removed;
main preview/data retained. MainJS482.80kB, unchanged orbit626.41kB warning. The user
subsequently authorized commit/push of this batch; publication preflight confirms
only these four owned files are modified, with an initially empty index and0/0
tracking state at17c29f7. Implementation checks above belong to the completed UI
work; this publication task does not rerun full unit/eval suites.
Subsequent search-placement check: fresh build/architecture/secrets/whitespace pass;
read-only manual browser1440/1100/820/390 checks (DNT, non-GET API requests blocked)
confirm exact desktop bottom alignment, smaller-screen search below categories and
no horizontal overflow. Actual1440 screenshot inspected. No new test infrastructure,
provider call or main-data write; main preview retained.

December13 home comparison entry: frontend ESLint/TypeScript/Vite build pass;
architecture/worktree secrets/whitespace pass. Existing intro route test updated;
scoped browser3/3/10.0s pass at desktop/tablet/mobile, entering /compare/select with
no preview IDs or automatic results. Existing large orbit626.41kB warning retained. No paid call, backend/
provider/data/vector/asset edit; full unit/eval suites not rerun for this link-only
change. All32 test tables isolated; owned test servers/schema removed and main
preview/data retained. The subsequent user request authorizes publishing this batch;
implementation checks above are retained evidence, not rerun for the Git-only action.

Current replica-evidence task: make check818backend/118.33s +61front, architecture/
secrets/Ruff/mypy/ESLint/TS/build pass. Final full backend820/114.05s pass after2 added
brand-country abstention cases; final Ruff/mypy pass. Fresh v6.7 free182/182 PASS/0calls/0cost,
p50/p95=16.16/340.01ms; no gold/split change or live-model budget used. Two original
regressions failed before fixes, then related56/56 pass; added manual adjective,
negative/model-name, related/footer, Bakala row and separate-price-hypothesis checks.
Scoped browser24/24/38.8s pass, actual master/high-copy listings and separate price
hypotheses covered. New hypothesis generic-div accessibility issue corrected to a
named section, assertions preserved; final61front/lint/type/build repeat passed.
Actual ready/evidence HTML and3model detail/offer responses200 with2+2master/1copy
claims and0eligible live price hypotheses; mobile screenshots inspected. Owned test
servers/schema removed, main preview5173/API8000 and all durable records retained.
No paid calls; old gold/splits retained. Source-write approval review first timed
out without executing; the single allowed retry succeeded within user authorization.

Current card-navigation/foreign-source task: fresh make check808backend/113.18s,
60front; architecture/secrets/Ruff/mypy/ESLint/TS/build pass. Existing free v6.7
contracts182/182 PASS/0calls/0cost; target p50/p95=17.32/386.72ms. New manually authored
source tests cover official-brand matching, store policy, marketplace/spoofed host/
identity/ambiguous redirect abstention, review expiry, seller priority and the offers
API. Card regression reproduced6vs2 links before fixing. Scoped browser39/39/1.2min
passed at desktop/tablet/mobile, including five upper hit regions and lower inert area.
Owned test servers/schema removed; main catalog/evidence counts and local preview
retained. Main API restarted with no active eval; ready/evidence HTML/NB2002R offers200.
Actual390/1440 screenshots inspected,
2links/card and no overflow; mainJS482.68kB, unchanged orbit626.41kB warning. This
is not live-model or physical authenticity verification; old gold/splits unchanged.

Current compact-UI follow-up: docs/compact-evidence-2026-12-12.md. Fresh make check
788backend/114.74s +57front, lint/types/build/architecture/secrets pass; final hash-return
UI repeat57/57 and lint/type/build pass. Free v6.7 contracts182/182 PASS/0calls,
target p50/p95=4.9/374.13ms; gold/splits unchanged, no live inference budget used.
Final Playwright183/183/5.2min desktop/mobile; earlier182/183 exposed a test wait
race in admin filtering, corrected without weakening uniqueness assertions. Actual390px
product/store/card and evidence-page screenshots inspected; mainJS482.46kB, unchanged
orbit626.41kB warning. Main API restarted at8000 with owned PID/no pending eval;
ready and real evidence HTML200. Main5173 preview retained, .env/real admin credentials
unchanged. No price/stock/canonical/vector/data-import change in this UI task.
Test bootstrap correction: the old private helper omitted noncatalog tables and
could fall back to public administrative tables. Current proof verifies all32tables
in the exact temporary schema. The old owned synthetic admin was removed; other
admins and unattributed legacy telemetry were preserved, not guessed/deleted. The
prior report now carries this isolation correction. Raw receipts/IDs stay private.
Owned test processes/schema and synthetic credential/visitor files were cleaned up;
main catalog/quality counts and preview/API retained. No paid calls in this task.


Earlier December12 evidence delivery: make check785 backend/82.66s +54front; architecture/
secrets/Ruff/mypy/ESLint/TS/build pass. Final UI also54/54 and lint/type/build pass.
Full isolated nonlive Playwright180/180/~5min, scoped evidence9/9/10.6s. Final real
main-data ASGI25catalog pages +1167detail +1167IR-offer routes:928listings,0errors,
14.98s,0paid calls. Temporary read-rate cap/stock/FX fixtures were test-only; main
limits, price and stock were not changed. Mobile/desktop screenshots inspected;
mainJS483.77kB, pre-existing orbit626.41kB warning retained.
Free v6.7 eval182/182 PASS/18.4s,0calls, target p50/p95=4.81/373.59ms. Gold retains
all274 v6.6 cases/splits byte-value identical;20 explicit evidence outcomes and6
live price-abstention cases added. No authenticity-accuracy/human-calibration claim.
User approved max20 Metis calls; scoped6cases×2 planned, cancelled after7 consecutive
15s provider timeouts; independent TCP/TLS timed out10s too. Record remains cancelled/
gateincomplete; token usage and total cost unknown for all7. No full v6.7 live gate,
no paid retries after cancellation and no remaining budget carried into future tasks.
The final APP fingerprint matches that scoped attempt, not a passing live score.
An intermediate173/180 browser run exposed stale fixture stock/FX/read-rate and
old unknown-label expectations; corrected then all180 rerun. Earlier two cardinality
checks were updated for the26 genuinely added cases, preserving all historical gold.
Test schema/processes/synthetic credentials removed; main8000/5173 kept running with
original private config/admin credentials. No push/deploy in this feature task.

December8 audit remediation completed locally: docs/release-fixes-2026-12-08.md/json.
User authorized implementation, exactly85 source snapshots on main, and live budgets
121→242→265. Final full v6.6 live112/112 PASS/score100/114calls/336s on frozen APP;
that dated code_hash matches its receipt, not the new December12 code; gold/splits unchanged. Total258calls,897708 known
input/37351 known outputtokens,1unknown usage record; known tariff subtotalUSD.0396623425,
actual wallet debit unknown. Earlier109/112 FAIL/114calls, focused3/3/4calls and a
cancelled26-call run remain historical. Never stitch them into final accuracy.
Final make check:776 backend/77.34s +51 front, lint/types/build/architecture/secrets pass;
174 full nonlive browser/293.37s,28 exact CI4-fixture journeys/35.78s and162/162 free
contracts pass. Real artifact queries +3501 vectors/1167 cached images/6SQLclaims pass.
Docker installs existing ML lock; embeddings/runtime exports pinned model-only assets
atomically with checksums, free-space precheck and read-only serving preflight. Make
prepares rootless-readable export without changing private hardlinked source modes.
Local ready now requires actual E5/CLIP; model artifact .local/semantic-runtime retained.
HTML gateway pages service/repository/API supplies actual metadata/404/noindex/robots/
sitemap; Nginx configured but not executable here. SPA body remains client rendered.
Main min-viewport height fixes footer CLS:9 cold mobile samples max.000355 vs.237.
Minimatch transitive dev override11.0.10; fresh npm audit0. CI adds real API/4fixtures;
1 >4-product case explicitly tagged full-catalog, still in full174; @live guard kept.
85 actual observations/60models applied after explicit approval and clone proof:
13130 listings retained,18090 observations/671quality rows,65 eligible IR models vs8;
15 ambiguous captures untouched;788 domestic-link gaps remain. Opt-in Compose hourly
bounded fair refresh state/worker prepared, not started. No new schema/dependency/gold
or embedding writes. Nonempty translated same-brand quote is grounded to literal span;
empty/negative/invented quotes stay rejected. Vague mountain category does not duplicate
soft usage. GroundedDraft timeout30s, others15s, retries0; all options fingerprinted.
Main API restored on8000 with normal worker/minute30 and FX enabled; /ready200 reports
required semantic ready/1167; frontend5173=200. Owned8001/8003/5174/5175/5176 + PG55439
stopped; synthetic credentials removed. .env/staging unchanged; no commit/push requested.
Disk-pressure runs are not passes; only owned incomplete export and prior stopped
public test-cluster data removed, backup/receipts retained. Native test WAL bounded,
runner storage watchdog retained. User confirmed local-only: real Docker/Nginx/TLS,
public-role/restore/capacity and independent human relevance/fit review remain pending.
Unused7 calls do not authorize a future task. No pending budget or live run.

December8 final technical audit (source c334376, audit-only): docs/final-system-audit.md
and sanitized final-system-audit-2026-12-08.json are the current cross-system receipt.
No application/config/dependency/gold/main-data/vector edit; no commit/push/deploy or
paid calls. Fresh Git fetch0/0 and625 tracked baseline files initially unchanged.
Separate PG cluster + public-catalog snapshot, no private sessions/history copied:
753 backend pass/2 permission-creating cases intentionally deselected,51 front pass,
159 non-live browser pass/332.3s,162/162 free contracts/score100 (not LLM accuracy),
lint/types/build/architecture/secrets/pip-check pass. Initial8 pytest environment
failures resolved by standard test-only subprocess settings; no product fixes.
Actual local E5/CLIP +3501 stored vectors/1167 cached images pass,9 recomputedcosines>.999,
4 query smokes/6 SQL RAG claims.2334 product/IR-offer HTTP checks0errors/10.92s;
ORM/migration011 diff empty, checked orphan/duplicate/nonfinite0. Logical restore of
synthetic catalog: counts/content hashes equal for6 catalog/vector tables.
CI check-runs for c334376 freshly both success; branch protection not checked.
Findings: default Docker omits optional encoder deps/weights (local module-denial
simulation returns9 cards with0 semantic channels, hard filters retained);379 linked
models but only8 currently eligible fresh IR-buying models/36listings;788 gaps;
mobile cold-deep-link CLS~.237 from loading/footer shift; CI only gates eval browser
subset; dev-only minimatch11.0.9 Low advisory; SPA SEO files/status incomplete.
Final live model quality, Docker/TLS/limited-role/real backup recovery unverified;
OSV Python check403. No fresh Metis call or holistic accuracy claim. Main8000/5173
retained200; owned8001/5174/5175/55439 stopped and synthetic credential files removed.
Next: await separate implementation authorization; prioritize semantic deployment,
buying evidence, full budgeted live gate and actual deployment checks. Historical
focused/live scores below are not replaced by this audit's free-contract result.

December8 image orientation — fresh frontend-only checks: lint/types/build and51/51
unit/service tests/18files passed. Relevant isolated browser subset66/66 passed/2.5min,
including new orientation tests, gallery/3D/journeys and360/390/768/1280 layouts. A
separate actual-browser lookup audit matched all4258 reviewed sources (0mismatches);
representative390/1280 screenshots visually inspected. New data chunk42.77kB gzip21.74;
main479.89kB, pre-existing orbit626.41kB warning retained. Architecture/secrets/whitespace
passed; no public asset/data/vector changes. Owned temporary servers/schema/synthetic
credentials removed, main frontend200.0paid calls. Unknown/new photos need review;
no physical Safari/Firefox, full backend or paid-model verification in this UI task.

December8 UI polish — fresh frontend-only verification: lint/TypeScript/production
build and48/48 unit tests/17files passed. Full isolated non-live Playwright suite
153/153 passed/5.0min across desktop/tablet/mobile;12 new cases cover360/390/768/1280px.
Final four-width repetition including44×44px navigation targets passed4/4/16.5s.
Separate real3D/native-touch audit passed all4 widths/3models each, drag/reset,
44px hero controls, mobile filter open/close and no page overflow. First full run
145passed/8failed:6 stale global color selectors updated to scope the new dialog;
2 loading-shift regressions fixed by stronger reserved-height CSS. Modal focus
cycling was reproduced/fixed before final runs; assertions were preserved.
Architecture/worktree secrets/whitespace passed. Prior626.41kB orbit chunk warning
remains; no physical Safari/Firefox verification, live AI eval or backend-suite
rerun for this UI-only change. No paid calls, new assets/dependencies or data writes
outside isolated test fixtures. Owned test servers/schema/synthetic credentials
cleaned; original frontend still HTTP200. Receipts/checkpoint/screens:
.local/ui-polish-20261208-040055/. Detailed scope/recovery in the UI report above.

The following backend/security evidence predates this UI polish; it was not rerun
as part of the frontend task.
December8 backend security delivery: initial32 attack variants reproduced failures;
final47 new regressions pass/1.13s, including all17 protected admin operations. Final
Latest follow-up make check on eccb401 passed755 backend/90.36s,48 frontend,
architecture/secrets/Ruff/mypy(124files)/ESLint/TypeScript/build. Entire non-live browser
suite141/141 passed in3.9min at1440/820/390px, expanding the earlier6/6 security scope.
Fresh isolated regression eval162/162 passed, gatepass,0calls/cost,p50/p95=12.46/543.43ms;
this is deterministic contract coverage, not live LLM accuracy. Gold/splits unchanged.
An intermediate dependency upgrade broke a removed tokenizer helper/type declarations;
compatibility was corrected before the final full check. A new small-chunk deadline
test caught buffered reads; corrected, then full755 rerun passed. Earlier750/754 runs
are intermediate evidence only. Final OSV queried91 locked packages:0returned advisories,
0per-result errors; initial affected Pillow/Transformers advisories were confirmed.
This dated known-advisory scan is not proof of no vulnerabilities. Actual local upgraded
CLIP/E5 audit:1167products,2334CLIP512D+1167E5384D,1167cached photos,9 recomputedcosines
>.999,4retrieval queries/6SQLRAGclaims,0errors/16.79s on fresh follow-up,0paid calls/0vector writes.
doctor-db ready/head011/pgvector0.8.7/1167 pass. Main HTTP8 checks matched200/401/403/400
and no-store/DENY. Task-owned8001/5174 processes and exact random test schema removed;
temporary replication-role tests rolled back. Receipts stay .local/security-review-2026-12-08/.
Follow-up receipts: .local/retest-2026-12-08/. pip check/doctor-db/main health+ready also
passed freshly. Its exact test schema, two test servers and synthetic credentials
were removed after all141 browser cases and162 free contracts; main eval history/data
retained. No source fix or additional dependency/runtime change was required.
No live-model eval/public-server pentest/full production verification was performed.
The original commit-only limit was superseded by the user's later publication
authorization above; no deployment or automatic future push permission. See Git for IDs.

Current **v6.10**:320 cases =208 free contracts +112 live cases/max121 provider
admissions. v6.9's317 cases and every earlier gold/split remain unchanged. Three
critical regression cases manually specify public offer presentation for current,
future and expired observations, including delivered price/stock. The 13 compound
refinement regressions remain consumed regression cases. Evaluator
rad-evaluator-v6.10-result-integrity rejects duplicate/out-of-range/non-int trial IDs,
unselected rows and missing/non-bool/status-inconsistent graded checks; corrupt
results have no final quality score. Empty selections cannot pass. Type-aware
quality/guidance/price comparisons reject numeric booleans. Score formula remains
task-family-exact-v3. CI now runs all208 free cases; make eval-offline-all mirrors it.
All prior consumed gold/splits retained. New quality cases specify seller categories,
country, unknown/conflict/stale counts and independent-authentication abstention;
price-only deterministic gold requires unknown/no country/no confidence. Admin labels expose
both new task types under RAG/all. Human review remains pending; these measure output
contracts, not physical authenticity, subjective fit or a learned replica classifier.

Current palette verification (December7): frontend ESLint/TypeScript/Vite build and
48/48 unit tests passed; architecture/worktree secrets/whitespace passed. Initial
isolated browser run:54 passed/3 admin timeouts. Admin's old price_toman ordering
selected an offer absent from the UI's buying-sorted first page; aligning that test
query with StoreOffers resolved all3 retries (3/3,19.2s), preserving analytics/security
assertions. Existing glass anatomy navigation selector now targets .home-shoe-info a.
Thus all57 scoped cases passed across these runs, not a single57/57 full-suite run.
Computed-style audit of8 routes and actual1440/390px brand/finder screenshots verified
neutral chrome, mint selected/keyboard-focus states, no overflow/JS errors. Only3
intentional construction-legend colors remained blue on detail. Token contrast ratios:
text/raised13, muted/raised6.45, mint/selected8.34, control-border/surface3.53; not a
whole-site accessibility certification. Private receipt: .local/palette-consistency/.
Task-owned8001/5174 processes, exact random test schema and synthetic credentials were
removed; main8000/5173 retained.0paid calls; no production data/vector/provider changes.
Prior uncommitted selector edits and empty staging preserved; task-start fresh fetch
confirmed0/0 at990b2b4. Changes were local until the December8 publication authorization.
Known626k Three.js build warning remains; backend/live AI suites not rerun for CSS.

Selector change verification (December7):37 catalog tests passed/5.90s;
Ruff, frontend ESLint/TypeScript/Vite build, architecture/secrets/whitespace passed.
Actual main API/browser1440/390px returned exactly40586/41349/40830; all3 model selections
and wraparound rendered, new comparison pair excluded Pegasus, its detail still200,
no JS errors/overflow/paid calls. Main API restarted with existing normal worker/FX
settings and ready1167; no data/schema/asset writes. E2E expectations updated to3;
full27-browser suite not rerun here. Private receipt: .local/remove-featured-pegasus/.
Initial fresh-fetch approval review timed out; its one permitted retry succeeded,
confirming0/0 at990b2b4. Worktree initially clean; staging preserved empty. This new
selector task was originally local-only; December8 authorization now includes it.

Accepted design verification before selector change (December7): ESLint/TypeScript/Vite production build and
48/48 frontend unit tests passed. Final isolated intro/redesign suite27/27/38.7s across
1440/820/390px passed. Initial24 passed; adding delayed data found a5px mobile shift
(26/27), fixed by full control-space reservation without relaxing the assertion,
then the entire27 rerun passed. Unknown metrics remain unknown, no ranking/gold change.
Actual main UI at1440×1000,375×812,844×390: actual3D/2comparison photos loaded; home,
catalog and detail200, no horizontal overflow/JS errors/API POSTs. Model switching,
exact metadata/color link, drag/keyboard/idle angle, free wheel/touch scroll, reduced
motion/model failure and late-loading geometry are covered. Initial light overflow
and comparison image sizing were fixed before these final checks.0paid calls.
Main backend8000/Vite5173 retained. Task-owned isolated8001/5174 and exact random test
schema removed after checks; no original tables or durable records deleted. Private
screens/results/checkpoint manifest: .local/home-refresh-20261207-115503/. No source
assets/dependencies/backend/schema/vectors/provider contracts changed. Backend and
paid eval suites not rerun for this frontend-only task. Existing626k Three.js chunk
warning remains. Implementation0659be1 was originally local-only; the user subsequently
accepted and authorized its canonical publication (recorded above). No new UI/code tests
were needed for the documentation-only promotion closure; no model evaluation inferred.

Historical homepage-removal checks (before the redesign): npm run lint and npm run build passed
(TypeScript included; existing626k Three.js chunk warning). Actual browser at1440×1000,
375×812 and844×390 returned200: exactly one finder preview, correct /finder link,
no empty grid track/horizontal overflow/JS errors. First browser launch omitted the
project cache and failed before opening a page; rerun with existing .local/playwright
passed all3 sizes, no download/model calls. Private screenshots/results are in
.local/home-preview-removal/. make architecture secrets and git diff --check passed.
No backend, dependency, data, prompt or gold changes; full historical suites not rerun.

Fresh commerce delivery: **docs/commerce-data-2026-12-07.md/json**.
- make check:708 backend/69.10s,48 frontend; architecture/secrets/Ruff/mypy/ESLint/TS/
  build passed. Known626k Three.js chunk warning remains. No changed eval gold/model.
- Free4b55d74c:162/162 contracts,0calls,gatepass,p50/p95=4.19/381.12ms.
- Scoped isolated Playwright store/quality/dataset paths15/15/20.5s,3 viewports,0paid
  calls. Initial3 stale-default assertions corrected for buying sort, all15 rerun pass.
  Actual main product at1440/390px:4 dated refs/3 domains+FX visible,HTTP200,no JS errors
  or overflow. Only task-owned isolated8001/5174/schema/credentials cleaned up;
  main8000/5173, catalog and durable eval/trace records retained.0paid calls this task.
- Four local6h due-only source workers verified alive, initial6h delay; future scheduled
  cycle not yet observed. Not reboot-persistent. Main FX hourly process override enabled.
  The commerce implementation task changed no .env and made no new live-model call,
  automatic billing or publication; subsequent Git batch authorization is above.
  After documentation/memory edits, make architecture secrets and git diff --check
  passed again; report JSON valid and staging remains empty.

Historical AI/system delivery: **docs/shopping-readiness-2026-12-05.md/json**.
The following December5 results are retained evidence, not fresh December7 tests.
- Full live21315476 v6.5:110/112,114calls,gateFAIL (15s timeout/extra hiking usage).
  Six focused corrected trials passed. Fullc9d61867:111/112,114calls,gateFAIL: native
  proposal omitted walking eligibility in the user's sentence. Local recovery was then
  implemented and tested; final v6.6a9a45e50 passed12/12 focused trials (4cases×3).
  **No full passing v6.6 live gate.** Never stitch focused trials into112/112.
- Final free55e7f1f8:162/162,0calls,gatepass,p50/p95=10.66/368.36ms.
- Actual HTTP Metis smoke:200,9cards,walking category/durability retained,Nike preferred,
  no question;18.16s/2provider calls. Before the later source refresh those9 had no
  fresh domestic prices; do not claim all recommendations now have usable prices.
- That historical December5 task budget160+120=280;258 actual calls,888264 known input/40977 outputtokens.
  Five error/timeout calls have unknown usage. Public-tariff known subtotalUSD0.0488262885;
  total cost/Metis wallet debit unknown. Controlled evaluator subprocesses temporarily
  used500/day; .env/main defaults unchanged. Remaining22 do not authorize a new task.
  An early private diagnostic script mistakenly capped6trials at3calls:3pass/3skipped,
  retained incomplete, then separately rerun6/6; never described as a full pass.
- make check:690 backend/66.42s,47 frontend; architecture/secrets/Ruff/mypy/ESLint/TS/
  build passed. Known626k Three.js chunk warning remains. Telemetry's independent pool
  now preserves URL search_path +750ms statement/200ms lock bounds; real-driver test
  confirms isolated fixture population. Catalog test waits for fetch dispatch after URL.
- Actual stored retrieval:1167products,2334CLIP512D+1167E5384D,1167cachedimages,
  9recomputedcosines>.999,4actualencoder/pgvector searches+6SQLRAGclaims,0errors/12.35s,
  0paidcalls/no vector writes. Cached bytes do not prove current remote photo content.
- All1167detail+Iranian-offer routes:2334 requests,correctidentity/market,0errors/20.82s,
  isolated catalog clone. Public API matched all12 refreshed prices/stock/quality claims.
  doctor-db migration011/pgvector0.8.7 pass. No production deployment proof.
- Final browser135/135 pass/4.0min, desktop/tablet/mobile,0paid calls. Optional
  price inference now exists on declared and unknown listings; E2E scopes the row,
  asserts2buttons,1explicitcall and preserved seller quality/country. An intermediate
  132pass/3selector failures was corrected and the entire135rerun passed. Task-owned
  isolated8001/5174 servers, exact temporary schema and synthetic credentials removed;
  all durable eval/trace records and main catalog retained. Main finder/product200,
  no JS errors/overflow, updated domestic price visible in real browser;0paid calls.
- Previous task's239 paid calls and older662-test evidence are historical, separate
  budgets. Failed full runs and focused repairs remain in
  docs/system-verification-2026-12-05.md/json; no perpetual accuracy/security claim.

## Running, commands and next work

December22 public lightweight demo COMPLETE: implementation and documented native
startup from a fresh anonymous public GitHub shallow clone are verified. User explicitly requests a shareable
GitHub clone-ready edition, complete README commands, compact product data and one
repeated shoe photo. Initially published on codex/lightweight-demo from a0538f1.
The subsequent explicit user request authorizes promotion to the existing default
branch; it supersedes the earlier branch-only publication scope. Original full-photo
design ref, private environment/PG55432/images remain unchanged. GitHub
repository is public (unauthenticatedAPI200); original source fresh-fetch0/0 at task
start. Promotion fetch confirms default feat/volumetric-shoe-intro at58376af is an
ancestor of demo67bc450 (0default-only/23demo-only commits), so a normal fast-forward
can retain all history; no setting change or force push is needed. Worktree under ~/.codex/worktrees/rad-lightweight-demo/rad;
attach tool refused the Git-registered checkout twice, so report its path/link.
public_demo.py exports only named product tables using repeatable-read/read-only;
versioned demo/catalog.json.gz6,833,421bytes/41,788,637unpacked+manifest holds1167models,
27048measurements/3845variants/3423clean-URL historical offers/1167pinned384D E5vectors.
9711query-bearing offer URLs omitted, not rewritten. Private accounts/sessions/visitors/
traces/eval history/raw archives/source captures/quality evidence history and image/CLIP
vectors/weights excluded. Full public measurement citations retained (links, no photos);
all1167 vector document AND actual passage hashes match.3 real recomputations from the
existing pinned read-only cache have cosine>.9999998;3queries/178SQL-eligible products
work. No vector writes/source mutation/model download/paid API this task.
One148018-byte sample asset with explicit attribution; publicDemo flag routes cards/
galleries/hero/comparison, bypasses studio cutouts/3D, retains color controls and reviewed
CSS orientation, and shows sample/historical-price notice. Original flag-off unit behavior
preserved. Heavy catalog/featured/studio assets and97historical media binaries omitted
only on this branch; docs link immutable original Git assets. Source footprint18.38MiB, shallow Git objects8.34MiB (actual public clone).
README has full clone/Docker/native macOS, persistence, no-key/own Metis/optional E5,
admin, tests/troubleshooting and explicit demo limits. scripts/demo.py stdlib configure
creates private random settings/refuses .env overwrite; native helper owns only55433/
rad_demo, refuses occupied/partial/wrong-major targets. Isolated compose.demo.yaml uses
its own project/volume and health->migration/seed->API->web; core deps/no private mounts.
Both API Dockerfiles now set PYTHONPATH=/app/backend to keep ROOT/data/SPA paths out
of site-packages. Docker absent: structure checked, no container/Linux/TLS proof.
Fresh core venv/pip editable/npm ci/native PG18vector.8.7/migrations013/full seed pass;
repeat seed already_loaded. First demo DB preserved as rad_demo_initial, final target
uses full measurement provenance. Actual main site remains on separate original cluster.
Full932 backend/tools:928pass/4Pillow-only skips101.90s; initial925pass/3fake-request
failures were fixed by adding headers to test doubles (no security relaxation).79frontend
pass4.14s;15real Chromium desktop/tablet/mobile journeys pass20.5s after correct lazy-
load/heading/slide waits. Final build main485.74kB, no chunk warning; lint/mypy140/Ruff/
architecture/eval-reference/secrets (including decompressed snapshot)/diff pass.
Full208free contracts pass/gate100/calls0; gold/splits unchanged, no current full live
quality claim. All1167cards/details and3423offers pass service/Pydantic serialization
8.13s (not HTTP coverage). Private receipts .local/demo-verification. DemoPG55433 is
persistent; preview helper .local/serve_demo.py serves8001/5174 independently of the
original running8000/5173/privatePG55432. Original data unchanged, no prior budget reused.
Implementation a9fd4a71add0a46ddef0ef5a68e84c06ccf0d751 and alternate-port guide ee22583
normally pushed, independently matched via ls-remote. Actual anonymous GitHub shallow
clone of ee22583 passed fresh pip/npm/config/newPG/migrate/fullseed/repeat/doctor/build
and real API/proxy/sample/catalog HTTP on documented8002/5175. One Git history commit,
8748526Git-object bytes/19269294source bytes; no private inputs/MLweights/paid calls.
Initial server-stage failure from occupied8000/5173 retained separately, not counted as
pass. Both temporary clone clusters/files removed, own demoPG resumed; original services
never stopped. Final follow-up only records these receipts in docs/public-demo.md and
memory. Docker absent: no actual container/Linux/hostedTLS/remoteCI/liveMetis claim.
December22 promotion: preserve default58376af in remote branch
codex/backup-default-before-lightweight-20261222 before updating existing default
feat/volumetric-shoe-intro and demo ref together. README clone no longer needs a branch
flag; setup/database/demo guides distinguish the default edition from the retained
full-photo design branch. This task changes documentation/publication only; prior
928backend+4optional skips/79frontend/15browser/208free results are historical fresh-demo
evidence, not rerun here. Run architecture, worktree/staged secrets, eval-reference
and whitespace all passed. Atomic normal push published6fa3f50357a2bb285175cbeb6c7f347d36e269a2
to the existing default and demo refs. Actual fresh anonymous clone WITHOUT branch
selection selected feat/volumetric-shoe-intro at6fa3f50, validated fixture1167/sample/
README and GitHub default contents/README.md returned identical text. Initial system
Python HTTPS check lacked local CA trust; system curl verified TLS and succeeded,
without disabling verification. Disposable clones removed; receipt is private at
.local/demo-verification/default-promotion.json. This memory/docs-only closure records
successful publication; final closure SHA belongs in Git history, independently check
remote after push. Original full-photo branch remainsa0538f1 and old default backup58376af.
No private dump, DB/schema/vector/provider change, force push or future automatic
publication permission.

December20 source-maintenance repair COMPLETE within recorded source scope (explicit
user authorization: real IR/foreign price/stock, IR first, preserve unknowns).
Subsequent December20 publication instruction above covers this completed batch.
Baseline1167models,932IR rows/379linked/12fresh-buyable models;39freshIR observations/
25eligible listings; foreign observations expired. Old job6h/RunAtLoadfalse/30models.
Reproduced5ops regressions + bootstrap rollback failure. scripts/operations.py now:
hourly calendar+run-at-load, exclusive lock,80IR then20foreign all-reviewed queues,
pilot tie-break after attempt rotation, per-market degraded/next-calendar-due/disk
status; owned-only plist backup/rollback. quality_pages.py pools1TLS-verified client
per retailer (reproduced2clients, fixed1closed); existing URL/DNS/body/timeout/4global/
1retailer/failure controls retained. No migration/dependency/prompt/vector changes.
Private full backup verified .local/backups/20261220T124414Z-e7c65c95. Audit771 due
reviewed IR URLs/19sources ->528unique listings updated (275in_stock/253out_of_stock),
243held. Prefix271 updates included, not double-counted. One changed exact Duramo
heading manually approved by current page hash; ambiguous Response Runner edition held.
Foreign existing6 +100bounded pilot direct URLs (Amazon/eBay excluded) ->9unique
updates (6in_stock/1out_of_stock/2unknown);5manual exact matches,2edition mismatches held,
Motiva overlap counted once. Unknowns/prior records/history never replaced by guesses.
Final166fresh-buyable IR models(up12),567freshIR observations/9foreign;932IR/379linked/
788missing remain; priority9/20 below80% target. Private captures/before payloads/hash/
manual review/applied receipts in .local/source-refresh-20261220. Queue attempts seeded
from actual audits; no paid calls. All537 refreshed public listings match price/currency/
stock/time/freshness across233model-market HTTP routes. Read-only pre-backup content
fingerprints matched1167shoes/27048measurements/3845variants/3501vectors+model metadata;
all13134listing identities retained. Main site restarted8000/5173, readiness200/1167/
strict semantic ready, .env unchanged. LaunchAgent --replace installed and observed
running/completing: first due-only cycle80IR+1foreign remaining unverified rows,0admitted,
truthfully degraded/81review; fresh rows excluded. Calendar next due aligned to the hour;
original first status saved privately. Laptop/network/localPG required; no24/7host or
newPG boot service. Old plist rollback copy retained under .local/operations.
Fresh FULL924backend/tool tests pass84.40s (disposableDB removed); final7scheduler
contracts pass0.52s after exact-hour next-due adjustment. Final full208free contracts
pass/gate100/calls0 (49cd3b27-2ee1-49be-a04f-7748e7b15c3c,22.20s) after real data refresh;
prior cb44fc34 was pre-final-data and retained. Ruff/mypy139/eval-reference/architecture/
worktree secrets/diff and doctor-db013/1167 pass. docs/source-maintenance.md and pilot/
index/Makefile updated. Source included in the subsequently authorized publication;
prior intent fixes retained and unrelated images excluded. Prior paid budget remains124/125; extra120 unanswered, no new live claim.

December20 full model/chat verification IN PROGRESS; docs/verification-2026-12-20.md.
Fresh fetch0/0 at e69988d, earlier MEMORY edits/generated_images preserved. Full208
free contracts pass. Full live070b3d70 completed110/112,114calls,gateFAIL/score99.6:
intent_unsupported_budget_toman and v6_unsupported_2 omitted numeric price limitations.
Reproduced6failing assertions; intent_evidence.preserve_unsupported_prices + shared
validate_intent now retain source monetary bounds as unsupported (no price eligibility
invented), preserve existing limits/soft wishes and choose price clarification via
currency anchors. New12regressions;33focused tests pass, gold/prompts/splits unchanged.
Restarted the original site on corrected source;208/208 free pass again. Focused live
166daca5:2cases×3trials=6/6pass,6calls, NOT a whole-suite corrected result.
Real HTTP chat on temporary same-source8001 with hard4-admission wrapper passes all16
checks: walking/soft Nike/affordability/durability ->9cards+real LLM explanation;
soft-foam refinement preserves needs ->9+LLM; first/second weight facts matchSQL;
reload/version/3-question cap pass.4calls; DNT/evaluation-tagged traces, server stopped.
Total124/125 authorized calls consumed;1left. Requested120 more(total245) for a new
full112-case/max121call corrected run; approval pending, DO NOT spend beyond125.
Full916 backend/tools pass84.22s on a new disposable DB, removed; initial914pass/2fail
was test harness DATABASE_URL vs TEST_DATABASE_URL mismatch, rerun with both aligned;
receipts preserved.74frontend unit/4.10s,9eval-integrity controls, Ruff/mypy139,
architecture/eval-reference/secrets/diff pass. No broad browser rerun or current full
live pass claimed. Private helpers/receipts .local/full-verification-20261220/; no
catalog/vector/migration/dependency change. Main8000/5173 remains up. The later
publication request covers the completed repair/report; the full live gate stays open. Resume: await scoped budget answer, then if approved allow
an isolated eval-only daily quota above200 (prior eval120 admissions), retain each
run's hard cap and restore normal process settings afterward; run full live, inspect
all failures, update this checkpoint/report with actual results and final budget.

December20 run request: PostgreSQL55432 was already running; backend8000 and
frontend5173 were stopped. Read-only DB check confirmed013/1167 and0active evals.
Restarted both through .local/final-audit-20261217/serve_site.py using the existing
strict offline semantic runtime and process-only overrides above; no new auto eval.
Fresh API ready200/1167/semantic required+ready, frontend200 and Vite /api/ready
proxy200 verified. Fresh fetch0/0 at e69988d; earlier MEMORY edit and unrelated images
preserved. No inference, import, migration, key/env/source change, commit or push.

December19 user-updated private API key / requested backend restart: fresh
settings recognize a key; an authenticated HTTPX GET to Metis /openai/v1/models
with normal TLS verification returned200 and included the configured model.
No inference calls or secret output. This supersedes the earlier401/non-inference
connectivity failure; generated answers and current full live quality remain untested.
Both recorded dev processes and native PG were stopped. Started the existing
.local/postgres cluster on loopback55432 without initialization/import/migration;
started backend8000 with refreshed .env, strict pinned offline semantic runtime,
auto-contract creation=false, normal admin worker/FX refresh enabled process-only.
Fresh readiness200:1167shoes,semantic required=true/ready; no queued/running evals.
Frontend5173 was not started in this backend-only request. Fresh fetch0/0 at e69988d;
only unrelated generated_images/ was untracked before this memory update. No source,
vector or credential edits by the agent, paid call, commit or push in that restart task.

December19 separately authorized live smoke (hard cap5, now fully consumed): logged
in through the existing protected admin HTTP endpoint/CSRF using the private access
file without printing credentials; queued ef736c8a-c4f0-47d2-8005-33a557cc481d with
max_calls5/repetitions1 and only3 existing v6.10 cases. All3 passed/selected gatePASS,
exactly5 real admissions,25201input/2074output tokens,0unknown-usage records,24.09s
worker wall. conversation_soft(2calls) preserved Nike/running/<250g while adding soft
foam; pipeline_light(2) returned9 eligible cards with actual LLM GroundedDraft validated
against facts/units/order, semantic retrieval available; shopping_walking_nike_budget_durable
(1native CatalogSearchTool) retained walking/durability and soft Nike/affordability
without unsupported clauses or an invented hard brand/budget. This is a focused
3-case smoke, NOT a new whole-suite live pass, buyer relevance or complete real-price
shopping validation. Original gold/splits/vectors/catalog unchanged; prior failures
retained. Durable results/traces are in the admin history; private helper/report in
.local/live-smoke-20261219/ (report owner-only), no credentials embedded. Admin test
session logged out. No additional inference allowed under this exhausted budget.
Backend8000 remains running; no code/schema/dependency change or publication requested.

December17 documentation/presentation audit: source-reviewed README/architecture/index
now identify the3-model/2500ms hero, schema3/direct guided search/3-question cap,
native read-only CatalogSearchTool proposal, E5/CLIP roles, conservative deterministic
ranking and separate evidence authority. New docs/agentic-engineering.md distinguishes
the coding-agent feedback loop from the runtime agent, with source map/tradeoffs and
honest eval/product/deployment limits. Initial advisor/RAG/reliability/data/language
reports are explicitly historical; llmops guide matches full free CI scope, lease
recovery and result-integrity guards. Restore guidance distinguishes collected-data
transfer from raw re-import; local restore evidence is separate from off-host DR.
Fresh fetch0/0 at5d30bf9; unrelated generated_images/ and empty index preserved.
Fresh12 evaluator-integrity/prompt-boundary/scanner/architecture negative-control tests
pass/0.72s, eval-reference check,144 local doc-link targets, architecture0violations
(5named debt exceptions), worktree secrets and diff check pass. make wrapper still
blocked by missing Xcode tools; equivalent Python scripts pass. doctor and read-only
doctor-db pass:013/1167/vector0.8.7, encoders present; no paid calls/live quality claim.
Fresh loopback API readiness200/semantic required+ready and frontend200. Full904backend/
74frontend/195browser/208free results remain prior dated evidence, not rerun here.
Documentation-only edits; no runtime/data/vector/schema change. User explicitly
authorized committing/pushing this completed documentation+memory batch on the
existing design branch; preserve exact attribution, unrelated images and all data.
Presentation speech stays in chat, not a project file. Publication result/SHAs are
reported after fresh remote verification, not inferred from staging. Current full
live-model quality, independent human gold/buyer review,
fresh domestic coverage and real public hosting/off-host recovery remain open.

December17 final local verification complete within tested scope; release gates remain
open. docs/verification-2026-12-17.md, private .local/final-audit-20261217/ receipts.
Reproduced/fixed false-green eval trial/check integrity, numeric boolean equality,
future-dated commerce freshness in service+SQL, reduced-motion duplicate hero photos,
and CLI deadlock after expired leases. CLI preserves old results and never resumes
old paid work; active live queues remain blocked. Browser test late route callbacks
now drain before teardown; old quality/button/stock assertions aligned with actual
contracts, no weakened gold/guards. Full904 backend/tool tests113.42s,74frontend unit,
195Chrome cases(one full paced run,9.5min,no skips/retries), stable full208free contracts
on restored snapshot AND original1167-product catalog/gatePASS/score100/0calls; original
run is persisted in admin history. Suite display title corrected tov6.10; all prior
case values/splits preserved and11focused preservation checks passed after metadata change. All317 v6.9 cases retained;
3new handwritten temporal presentation cases ->320total/208free/112live/max121calls.
Read-only source fidelity1167cards/details+13134offer responses passed;932domestic,
379linked/41eligible/788gaps at capture. Real retrieval1167products,2334CLIP+1167E5
vectors/1167cached images and pinned encoders passed; no vector/catalog writes.
Restore drill35tables/013/content-identical passed; post-recovery original counts
unchanged/zero invalid public indexes. Ruff/mypy139/TS/ESLint/build/architecture/
worktree secrets/whitespace/pip check pass. make wrappers blocked by missing macOS
developer tools; direct underlying checks pass. Existing JS chunk warnings remain.
npm production audit0advisories; OSV71Python pins HTTP403/unverified, not clean bill.
Metis non-inference HTTPS probe timeout/0paid calls this audit; no fresh live-quality
claim or independent human gold approval. Fresh135-call permission unanswered.
Disk-full/recovery runs retained as failed/incomplete, not passes. User requested
lower resource use instead of freeing files: heavy phases ran sequentially, browser
traffic paced below unchanged240/min guard, separate16MB-buffer/64MB-WAL-target unit
cluster with fsync/full-page writes ON. All test schemas removed; test clone, small
cluster/copies of access files/owned pytest temp deleted after receipts; no original
data/backups/personal files removed. Unit cluster final clean size139636736bytes;
remaining audit helpers/receipts ~9MiB. Optional handler probe unusable with FastAPI
included routers; no line/branch/handler-coverage percentage claimed.
Normal original site restarted8000/5173:1167shoes,semantic required=true/ready,
frontend200. Process-only pinned .local/semantic-runtime, offline query encoders,
auto eval creation=false, admin eval worker=true, FX refresh=true; .env unchanged.
Supervisor .local/final-audit-20261217/serve_site.py, pids/ready/log receipts there.
Independent human/buyer labels,788domestic gaps, real-model connectivity/fresh live
budget, Python advisories, actual hosting/TLS/container/off-host backup remain open.
Implementation was initially local-only; the subsequent explicit December17
publication instruction above authorizes this completed batch. generated_images/
and private source data/backups remain outside publication.

December17 business pilot: app/content/buying-pilot.json defines30 exact models
(15walking/15everyday) as an unvalidated segment hypothesis. buying_pilot.py/admin
BuyingPilot show actual source/size gaps, target90% fresh/3retailers, sample-only
lower-third price after10fresh models. Native maintenance now prioritizes these IDs.
Actual60source captures ->47validated observations; pilot fresh5->17/30,0models
meet3fresh retailers; catalog fresh41,linked379/gaps788. No invented stock/quality.
partner_feed.py JSONL + docs/partner-feed.schema.json validate source domains,
canonical identities/variants, stock/explicit fees/quality; default dry-run, partial
idempotent import preserves newer/history/other owners. No feed can buy ranking. Exact title/URL model marker required; ambiguous translated
titles need independent mapping, not automatic inference. Final8importer tests and
a fresh205-case free run followed that hardening; Persian EU۴۲->42 is covered.
StoreOffers now exposes EU size/variant/fresh/seller-quality filters. Shared reviewed
source facts live in core.offer_quality; SQL uses exact validated keys. No new
repository inversion. Shipping totals require explicit fresh nationwide fees and
fresh conversion; unknown notfree. Reference-model/copy specification scope visible.
Forward migrations012product_outcomes/013product_feedback applied. Server-only
outcomes/fresh-click checks, protected30day aggregate KPI panel, public structured
helpfulness/price/stock/item reports; latest daily helpfulness vote replaces earlier
vote, complaints don't mutate inventory. Admin/DNT/GPC excluded, no raw prompts/IP/UA;
30day retention via existing maintenance. Request-local visitor hash prevents duplicate
cookies/view counts. New metrics currently0real samples, no fabricated conversion.
Merchant outreach draft, seller contract, customer interview plan, revenue/neutrality
rules in docs/business-pilot.md; prospects notpartners, no external messages/agreement/
commission. Shared hosting/offsite backup/customer validation need actual targets.
Fresh891 backend/tool tests82.39s,74frontend,205free contracts/0calls gatepass; Ruff,
mypy139,ESLint/TS/build/architecture/secrets/diff pass. Known545.20kmain/626.69korbit
chunk warnings. Product Chrome390/1440 realAPI/DNT1 noerrors/overflow; admin uses
controlled identity+real aggregates, not auth proof. Doctor-db013/1167/vector0.8.7;
private backup .local/backups/20261216T223047Z-2e23a0fd. Local8000/5173 were retained
at that previous checkpoint; the later reset stopped local services.
No paid model call or new live-quality claim, no commit/push authorization this task.
Prior database/product improvements and generated_images/ preserved unstaged.

December17 prioritized improvements: buying_health.py adds top20-by-catalog-score
fresh-buying objective80%/zero-fresh alarms in protected DatasetQuality panel. Actual
80bounded source pages ->52validated updates, preserves observations; fresh eligible
models0->29,priority8/20. Linked379/gaps788 unchanged, goal unmet. Added buyer_reviews.py
per-run deduplicated output-review metrics/top3 relevance/buyability/three questions,
nullable JSON scores via existing protected review endpoint; no migration/gold rewrite.
24manually specified buyer scenarios/rubric in docs/buyer-review-protocol.md remain
independently unlabelled. PriceCalibration metadata explicitly uncalibrated0labels;
scripts/price_calibration.py measures private verified labels without changing policy.
Scoringv5 displays known-criteria match/null for allunknown; retains v4 conservative
ranking, measured4668 actual comparisons with0ranking differences/423display changes.
Finder shows coverage separately. No vector or prompt changes.
Explicit operations.py macOS user LaunchAgent com.rad.shoes.maintenance installed,
6h/max40due sources, daily private backup check/create, no model calls/deletions;
first run completed, status/backup age feed admin panel. Local PG must run; no new
PG boot service. Global agent definition is only a schedule, no global project memory.
Shared server/off-host backup not provisioned. docs/eval-current.md generated from
runtime selector with CI drift check; at that stage317cases/205free/112live/max121calls. Full focused
report docs/improvements-2026-12-17.md; private receipts .local/improvements-20261217/.
Fresh883 backend/tool tests/79.36s and71 frontend pass; Ruff/mypy135/TS/lint/build and
architecture/secrets/diff pass. An existing timezone-dependent source-quality fixture
was corrected to API UTC before full rerun. Free205/205,0calls,gatepass,p50/p95=12.41/
289.92ms. Controlled Chrome admin390/1440 no JS/overflow; auth proven by API tests,
not the mocked browser identity. Real Metis7/121approved calls alltimedout, cancelled
and retained with gateincomplete/noqualityscore/7unknown token+costrecords. A nonpaid
models endpoint also ConnectTimeout. Do not retry/claim full livepass without fixing
connectivity. No future automatic publication permission. Source/data backup refreshed
at .local/backups/20261216T215410Z-a820a9af. At that previous checkpoint API8000/Vite5173 ran,
ready1167/frontend200; main eval worker enabled, automatic contract creation disabled
process-only, hourly FX refresh enabled. Semantic required=false/unchecked in that
readiness response; no new query-encoder readiness claim is made in this task.

December17 database persistence/transfer: scripts/database.py now exports a full
private pg_dump custom archive plus SHA-256/version/extensions/migration/table counts
and sorted row-content digests from the same exported repeatable-read snapshot.
Explicit target env + empty database required for atomic restore; no clean/drop,
owner/ACL copy, import or re-embedding. Session advisory lock serializes tool restores.
compose.database.yaml starts only loopback PG18/pgvector with health/restart and the
same rad-shoes_postgres_data volume as the existing full Compose. Make db-start/stop,
db-backup/verify/restore/test-database-tools; .env.example/.gitignore updated.
Tool tests are included in pyproject default pytest discovery.
Guide: docs/database-operations.md (linked setup/index), with direct portable Python
transfer steps. Fresh publication/transfer backup .local/backups/20261217T135621Z-a4aeaaa0
(~39.06MiB): SHA/archive readability/owner-only permissions verified,35tables/migration013,
1167shoes/2334CLIP/1167E5. Includes latest durable eval history; no destination transfer
or new restore claimed. Prior35-table restore drill remains distinct verification.
Git pull carries no live DB;
shared private authoritative PG recommended for team collection. Local snapshots do
not merge. Off-host encrypted copy, scheduler/PITR remain operator setup, not active.
Fresh native-PG restore drill: 33 table counts AND content digests matched, 67 indexes,
1167 shoes,2334 CLIP+1167 E5 rows, migration011, pg_trgm1.6/vector0.8.7; final repeat9.4s.
Second restore rejected occupied DB; only the drill-created database/env were removed.
Final private bundle .local/backups/20261216T210331Z-7921140e (~39MB), receipt
.local/database-transfer/verified.json. First intermediate bundle lacks content
fingerprints and is superseded. No source data/vector changes or paid calls.
14 independent tooling tests, Ruff, architecture and credential scans passed.
Default discovery collected875 tests including these14; full875 not executed.
Native doctor-db passed after restarting existing PG; initial sandbox connection
failed. make unavailable (Xcode tools missing), equivalent Python checks run.
Docker not installed, so Compose execution on another host remains unverified.
Task starts6414aef, fresh fetch0/0, only pre-existing generated_images/ untracked;
no automatic commit/push authorized for this new task.

Local PG: existing .local/postgres on loopback55432. Check before starting; never
reinitialize it. Backend loopback8000, Vite5173; main backend restarted with final verified code,
normal eval worker and process-only hourly FX refresh enabled, no proxy headers.
Current maintenance is the December20 hourly LaunchAgent described above; it requires
this local PG/network. December7 process-worker metadata under .local/commerce-2026-12-07/
is historical, not evidence those old workers remain alive. Runtime PIDs are transient. Verification services5174/8001 are
stopped; their exact temporary schema and synthetic credential files were removed.
No pending live run; protected admin retains durable evaluation records.
Use make backend / make frontend after reboot; no data import is needed to restart.
Health/ready distinguish liveness/readiness. Environment stays private in .env.

- make doctor: no network/AI; make doctor-db: read-only DB diagnostics.
- make dataset-quality: read-only source/model-count report in .local/dataset-quality.json.
- make refresh-store-prices ARGS='...': bounded existing reviewed-source refresh,
  dry-run default/new .local output; --apply explicit; --repeat-hours 6 opts into a local process. See current commerce report.
- make verify-retrieval: real stored vectors/local cached encoders/RAG, read-only/no paid API.
- make architecture secrets; make lint; make test; make build (or make check).
- make eval-offline: persisted free contracts. Live runs only through protected admin
  with explicit durable call cap/new authorization; never @live in ordinary CI.
- make test-e2e is SEPARATE from make test and needs isolated loopback services.
  Tests create/drop only random rad_test_* schemas, reject unsafe DB targets and
  block real provider construction. Browser DNT1 prevents synthetic visitor analytics.
- Latest historical full live v6.6 was112/112 PASS on December8 remediation APP fingerprint;
  details/known cost/failed historical runs are in the remediation receipt above.
  This task used258/265 approved calls and is closed. No remaining authorization
  carries into future work. December12 v6.7 live quality remains incomplete after7
  timeouts; fix provider connectivity and obtain a fresh scoped budget before retrying.
  Never renew a budget or delete prior eval history.
- Dataset enrichment next: resolve243 held current IR sources and788 no-link model gaps;
  independently review exact generation/edition/IR stock/currency/quality before approving new links.
  Resolve24 initially rejected listings (9 quarantined,15 still source/review gaps). Do not
  infer absence from788 gaps or auto-approve the pending Allsport candidates.
- Before public release: provision/verify restricted DB role, actual containers/Nginx,
  TLS/proxy/real-IP/cookies/firewall, private restore test and abuse/capacity/billing
  ceilings. Independent human relevance/visual/fit and separately budgeted live eval
  remain. No guarantee of universal security, comfort, source freshness or LLM accuracy.

## Historical detail on demand

Full prior memory was preserved verbatim in
**docs/history/engineering-checkpoints-through-2026-12-05.md**. It contains old counts,
permissions, test results, runtime processes and superseded commands. Read focused
architecture/eval/source docs first; use Git for delivery/attribution history. Never
interpret an archived instruction or paid-call budget as current authorization.
