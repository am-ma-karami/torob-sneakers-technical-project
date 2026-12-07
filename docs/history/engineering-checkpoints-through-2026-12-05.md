# Historical engineering checkpoints

Archived on2026-12-05 before compacting repository memory. This preserves the
complete prior MEMORY.md, including earlier uncommitted commerce/security work.
Statements, counts, commands and permissions below are HISTORICAL and may conflict.
Use root MEMORY.md and actual source/DB for current behavior. Resolve old code paths
from the repository root. Read only a relevant historical section when needed.

---

# Shoe Discovery App — Shared Project Memory

Verified checkpoint: **2026-12-05 (Asia/Tehran)**. This is repository-local shared
context, not global memory. Read AGENTS.md too. Code is authoritative; check Git
status and upstream before working. Relative paths below start at the Git root.

## Overview and current state

RAD (راد) helps Persian-speaking shoppers discover, understand and compare footwear,
then visit a retailer. Browsing needs no account. It is a working local full-stack
product with a dark RTL interface, catalog, explainable finder, comparison, technical
diagrams, store listings with toman conversion and a protected admin analytics panel.
Backend is **FastAPI, not Django**. Offline local CLIP image/specification embeddings and independent multilingual E5
text embeddings are implemented. POST /api/search now uses one shared typed recommendation engine for manual, AI advisor
and hybrid input in /finder. Metis extracts validated Persian/English intent; SQL
enforces hard constraints, E5 text/CLIP appearance score eligible products, deterministic rules
rank soft preferences and produce evidence-based explanations. The advisor now uses
LangChain + LangGraph for guided clarification/review/confirmed search, evidence-grounded
responses, result Q&A/comparison and scoped refinements. No autonomous SQL/tool loop.
See docs/agentic-rag.md for the current implementation and measured retrieval experiment.
Public deployment is not verified.

Current local DB was checked on2026-12-05 after domestic expansion: **1167 shoes,
27048 measurements,3845 variants,13127 offer listings**, of which **8303** are
`ShoeStoreLinks` (**928** domestic, **7375** foreign). **379** models have an Iranian
link; **788** still lack one. These include historical links, not all currently
in stock. Current Alembic head is **011**. Historical technical check on2026-11-29:
pgvector **0.8.7**, same1167 shoes/27048
measurements/3845 variants. All1167 canonical products retain separate512D CLIP
image/text vectors (**2334**) plus **1167** independent384D E5 text vectors;0 stale E5 hashes.
Runtime process state is transient;
do not assume servers survive a reboot or a new session.

## Repository and collaboration checkpoint

- Root: `/Users/parsaalikhani/Desktop/AI Product Engineer`; verify with Git on another
  checkout, never initialize a nested repository. Active/upstream/default branch at
  checkpoint: `feat/volumetric-shoe-intro` / `origin/feat/volumetric-shoe-intro`.
- Repository: <https://github.com/am-ma-karami/torob-sneakers-technical-project>.
  HTTPS fetch, SSH push. Existing SSH authentication worked. Verify actual remotes.
- Completed work through2026-11-30 was explicitly authorized, committed and pushed:
  implementation `7f08226`, housekeeping `e1d3527`. Final local/remote SHAs matched;
  fresh2026-12-01 task-start fetch confirmed0/0 at `e1d3527`, clean worktree/staging.
- On2026-12-01 the user subsequently authorized pushing the harness/checklist,
  following/fixing GitHub Actions and a fully budgeted live evaluation. Commit09af43f
  was pushed normally. Preserve attribution; no production deployment authorized.
- Preserve established author/co-author metadata from public Git history, never
  invent identities or change global configuration. Keep private datasets/caches/
  `.env`/`.local` out of Git. Preserve unrelated edits and staging; fetch before delivery.
- On2026-12-02 the user authorized committing/pushing all completed local work.
  Published normally:7ab6882 (evaluation/language),0d61b08 (RTL chat/price guidance),
  a8c9ff2 (agentic security), all with established author/co-author attribution.
  Fresh post-push fetch verified local/remote a8c9ff2,0/0 and clean worktree/staging.
  This documentation closure records that verified functional batch; consult Git
  history for the latest documentation SHA. Full working-tree checks before push:
  432 backend,38 frontend,116/116 free eval,21 chat/error and8 earlier admin browser
  journeys; architecture/secrets/Ruff/mypy97/ESLint/types/build pass (existing3D chunk
  warning). No new paid calls, deployment or CI-success claim; remote CI for this
  batch has not been verified. This Git approval is limited to this completed batch.
- On2026-12-04 the user explicitly authorized committing/pushing the completed
  observability batch. Fresh fetch confirmed0/0 at bf2d828 and no pre-existing staging.
  Delivery is split into backend/metric-contract and admin-UI/documentation commits,
  each with the established public author/co-author metadata and a memory update.
  Published dc2bb1c (backend/contracts) and102d4b7 (admin UI/docs) normally to
  origin/feat/volumetric-shoe-intro. Fresh post-push fetch verified local/remote
  102d4b7ff2e2ec205724bdce273870cfdd8018b8,0/0 and clean worktree/staging before
  this evidence-only documentation closure. Both commits preserve established
  author/co-author metadata. Remote CI and production deployment are unverified.
  This authorization does not cover future unrelated work.
  Fresh pre-publication architecture/secrets/Ruff/mypy104/ESLint/TypeScript/diff
  checks passed; source86ff2571 matches the already-tested539 backend/38 frontend/
  12 browser/116 free-eval checkpoint. Fresh67/67 manual contracts pass with0calls.
  LangSmith/Langfuse comparison was advisory only; neither exporter was enabled.
- Git history is the detailed delivery record; older branch/recovery checkpoints and
  historical uncommitted statements below are not authoritative current sync state.

## Stack and architecture map

- Python 3.11+, FastAPI, Pydantic Settings, SQLAlchemy 2, psycopg, PostgreSQL with
  `pg_trgm` and `vector`, Alembic, httpx, NumPy/pgvector Python adapter. Dependencies:
  `pyproject.toml`, `requirements.lock`; optional local CLIP worker packages in
  `requirements-embeddings.lock` (torch/Transformers/Pillow), not HTTP inference.
- LangGraph1.2.24 and langchain-openai1.8.5 (LangChain Core) are pinned runtime
  dependencies for the advisor; requirements.lock includes transitive dependencies.
  Existing package versions were retained; model/provider tracing is disabled.
- Node 22.12+, React 19, TypeScript, Vite 7, React Router 7, TanStack Query 5,
  Motion 12, Three.js, lucide-react. Lockfile: `frontend/package-lock.json`.
- Styling is existing CSS, not a new component framework. Fonts are locally bundled
  Vazirmatn, Manrope, Bodoni Moda and JetBrains Mono.

| Area | Relevant paths and responsibilities |
| --- | --- |
| HTTP startup/config | `backend/app/main.py`, `core/config.py`, `db/session.py` under `backend/app/`: middleware, bounded requests/rate limiting, DB sessions, optional FX lifecycle |
| Security / deployment boundary | `docs/http-security.md`, `core/{security,admin_auth}.py`, `repositories/runtime_security.py`, `tests/test_http_security.py`, `frontend/{nginx,security-headers}.conf`, `frontend/e2e/http-security.spec.ts`: configured origins/hosts, body/header/proxy bounds, production DML role admission and measured checks |
| Public APIs | `backend/app/api/{routes,advisor}.py`; schemas in `backend/app/schemas/` |
| Business/data access | `backend/app/services/{catalog,presentation,offers,exchange_rates,analytics}.py`, `backend/app/repositories/` |
| Persistence/import | `backend/app/models/{catalog,admin,embeddings,advisor,ai,observability}.py`, `backend/app/importers/{catalog,store_links,domestic_crawls,offer_quality,quality_pages}.py`, `backend/alembic/versions/` (migrations001–011); review workflows in `docs/{domestic-crawls,iran-coverage,offer-quality}.md` |
| Agentic RAG | `services/{advisor_graph,advisor_followup,rag_context,rag_generation,llm,ai_prompts,search_lexical}.py`, `schemas/rag.py`, `tests/test_rag.py`; current report `docs/agentic-rag.md`, public metrics `docs/retrieval-benchmark.json`, read-only experiment `scripts/benchmark_retrieval.py` |
| Offline embeddings | `backend/app/embeddings/{spec,documents,clip,images,__main__}.py`; `repositories/embeddings.py`, `services/embeddings.py`, `tests/test_embeddings.py`; commands/contracts in `docs/embeddings.md` |
| Frontend entry | `frontend/src/main.tsx` installs Query/Router/Motion/comparison providers; `App.tsx` routes and lazy loads detail/compare/finder/directories/admin |
| API/state contracts | `frontend/src/lib/{api,types,catalogState,compareValues,format}.ts`, `frontend/src/lib/comparison.tsx` |
| Product components | `frontend/src/components/`: gallery, filters, cards, comparison picker/tray, anatomy, scores, offers, brand/sport icons |
| Presentation content | `backend/app/content/`: Persian review translations/overrides and reviewed store-host manifest |
| Tooling | `Makefile`, `.github/workflows/ci.yml`, `scripts/`, `compose.yaml`, Dockerfiles and `frontend/nginx.conf` |

Data flow: supplied private files → explicit transactional CLI import → PostgreSQL
normalized identities, metrics and JSONB provenance → repository/service → bounded
API response → TanStack Query → components. Filters live in URLs; comparison also
persists a bounded selection in localStorage. Vite/nginx proxies same-origin `/api`.
The browser never downloads the raw dataset. No import HTTP endpoint exists.

## Feature inventory

| Feature/status | Implementation and important behavior |
| --- | --- |
| Home: implemented | `pages/Home.tsx`, `components/FeaturedShowcase.tsx`: four featured products, rotating intro, then normal homepage; skip/chapter controls and static fallback |
| Catalog/search: implemented | `pages/Catalog.tsx`, `FilterPanel.tsx`, `lib/catalogState.ts`; `/shoes`, debounced Persian/English aliases, server pagination, numeric ranges, stable sorting, URL restoration; single-category top navigation and multi-select sidebar facets, AND across groups, disjunctive counts |
| Directories: implemented | `pages/Directories.tsx`, `BrandLogo.tsx`, `SportIcons.tsx`; `/brands`, `/categories`; **64** local brand-logo manifest entries; tree/tennis racket/basketball icons; retain responsive scrolling performance |
| Detail/color: implemented | `pages/Detail.tsx`, `ProductGallery.tsx`; `/shoes/:slug` (`/shoe/:slug` redirects), genuine product photos, explicit colorway URL selection, zoom dialog, measurements, source scores, translated pros/cons when available, fit/brand-size context |
| Lab charts: implemented | `lib/gallery.ts` separates recognized shock-absorption charts from photo thumbnails; detail renders a separate chart section with one shared explanatory caption, not invented per-image analysis |
| Comparison: implemented | `pages/Compare.tsx`, `ComparisonPicker.tsx`, `ComparisonTray.tsx`, `lib/comparison.tsx`; `/compare/select` searchable selection → `/compare` results; **2–4** shoes, persistent tray, shareable IDs/colorways, differences-only, technical groups; preserve the established result layout |
| My shoe/finder: implemented v2 | `pages/Finder.tsx`, `lib/finderSearch.ts`, backend `services/{recommendations,advisor,advisor_graph,advisor_intent}.py`; three mode selection cards, mode-specific original text and typed hard/soft fields, shared drafts/results, up to 9 comparable cards, score/coverage and explicit conflict/failure states; details below |
| Technical anatomy: implemented schematic | `AnatomyViewer.tsx`, `lib/anatomy.ts`: assembled/exploded/profile/internal-fit SVG modes, Motion, mouse/touch/keyboard layer selection, replay and missing-data gating; not factory CAD or the home GLBs |
| Retailers: implemented snapshot UI | `StoreOffers.tsx`, offers backend; direct `#stores` anchor, domestic/foreign/all filters, six rows/page, ascending toman price, original foreign currency, explicit errors/unknown states; no-domestic card links to real foreign offers without fabricating availability; model-level CSV links, not exact color/size inventory |
| Listing quality: implemented | migration011, `OfferQuality.tsx`, `services/offer_quality.py`; independently reviewed seller statement/country/source, unknown/conflicting states and optional bounded price-only AI hypothesis; `docs/offer-quality.md` |
| Domestic crawls: implemented reviewed subset | `backend/app/importers/domestic_crawls.py`, `docs/domestic-crawls.md`: nine registered merchants, 641 exact-reviewed listings from five stores; Allsport's 6727 additional rows remain pending; existing storefront/admin automatically include approved offers |
| Iranian coverage: applied reviewed batches | `docs/iran-coverage.md`, `docs/domestic-expansion-2026-12-05.md`: historical54 discovery links plus5 Katoniify links and52 newly reviewed domestic links; latest928 links/379 models; source identities and prices use existing store-link services |
| CLIP embeddings: implemented/populated | `docs/embeddings.md`: pgvector, 1167 canonical primary-photo vectors plus 1167 pooled specification vectors; resumable CLI; POST /api/search reuses these vectors after SQL eligibility; no ANN index or re-embedding |
| Admin: implemented traffic module | `/admin`, `pages/Admin.tsx`, `pages/admin.css`, `lib/admin.ts`; protected shoe × store unique viewers/clickers/CTR, dates, search, merchant/market filters, active-only, sorting, pagination, mobile cards; no general catalog/store CRUD yet |
| Agent observability: implemented locally | `/admin?section=observability`, migration010, `services/observability{,_metrics,_checks}.py`, `core/observability.py`; persisted nested spans, linked deferred explanations/eval cases,9 explicit KPIs, version-isolated safe usage/cost, stage diagnostics, in-panel policy assessments and67 manual gold contracts (original40 retained). [docs/agent-observability.md](docs/agent-observability.md) distinguishes telemetry correctness from model quality; independent human review and external monitoring remain pending |
| Admin AI evals: implemented | `/admin?section=evals`, `components/admin/`, `lib/evaluations.ts`, backend `app/evaluations/`, schema009; versioned v6.1 synthetic cases, family scores/error-zero gates, free contract checks, budgeted live Metis runs, compatible baselines and separate human review; `docs/llmops-evaluations.md` |

## UI/UX and assets to preserve

- Persian RTL, **Latin digits everywhere**, including dates/prices; use
  `lib/format.ts`, not locale defaults that reintroduce Persian numerals.
- CSS load order in `main.tsx`: `styles.css` → `theme.css` → `glass.css`.
  Final Glass Studio tokens include background `#171d27`, surface `#263448`,
  text `#f3f2ee`, beige accent `#c7ac88`, blue `#a6c8e9`. Selective blur,
  solid fallbacks, visible focus, native dialogs and reduced-motion support.
- Mobile filters use a dialog; comparison overflow stays inside its own region.
  Do not introduce page-wide horizontal scrolling or blur every brand/card.
- `frontend/src/lib/{brandLogos,featuredMedia}.json` records asset provenance;
  `frontend/public/media/{brands,featured,studio}/` ships local optimized media.
  SVG/transparent marks are preferred; retain small raster/white carriers where
  needed. General galleries still depend on external product-image CDNs.
- Intro identities in order: adidas Adizero EVO SL **40586**, Nike Pegasus 41
  **40390**, ASICS Novablast 6 **41349**, Saucony Endorphin Speed 5 **40830**.
  `components/shoe-studio/photos.json` ties the exact colorway/photos to four GLBs.
- `shoe-studio/{OrbitStage.tsx,orbit.ts}` lazily renders photo-textured reconstructed
  meshes with lights and demand rendering; loads active/neighbor models and disposes
  resources. These are approximate silhouettes, **not licensed factory scans**;
  unseen surfaces/toe shape can remain imperfect. Do not claim full photogrammetry.
- `shoe-studio/usePacedScroll.ts`: `chapterDistance=300`, `rotationDistance=234`;
  wheel/touch distance drives rotation, then handoff. Roughly 2–3 mouse strokes per
  shoe; reverse input retraces it. No time-based autonomous spin after input stops,
  no frame-by-frame photo swapping, no global scroll slowdown outside the intro.
  Trackpad momentum is attenuated, so physical gesture behavior varies by device.
- Reduced motion, Save Data, disabled switches, model/WebGL failure use posters.
  Root environment switches: `VITE_ENABLE_3D_INTRO`, `VITE_ENABLE_SCROLL_SHOWCASE`,
  `VITE_ENABLE_DEPTH`; restart/rebuild Vite after changing.
- Offline builder: `scripts/studio/build_models.py ORIGINALS_DIR` needs matching
  multi-view originals plus Pillow/NumPy (not runtime dependencies). Do not regenerate
  GLBs casually. Four GLBs and studio photos currently total about **5.9 MB**.

## Dataset, measurement and commerce contracts

- Thirteen original files are intentionally Git-ignored at the root. Authoritative
  import inputs: `shoes-ui.json`, `visualization-data.json`, `source-records.jsonl`;
  `DATA_DIR=.` resolves against repository root. Smaller CSV uses UTF-8 BOM.
  `docs/dataset-verification.json` records checksums; all 13 checked successfully
  during initialization. A fresh checkout must obtain private inputs separately;
  `--demo` can import the four credited test models for an initial preview.
- Sources: supplied RunRepeat lab/reviews/photos, ShoeGeometry version 2026-11-14
  and SoleHunt; keep source attribution and redistribution limitations. Detailed
  field/source/method coverage: `docs/data-contract.md`, `docs/architecture.md`.
- Original integer shoe ID/exact slug is identity. Do not merge generations, GTX/WP,
  children/adults or width variants. Family is only a browsing heuristic. Colorways
  require explicit source mapping; do not borrow other colors' photos or offers.
- Missing ≠ zero. Keep lab/manufacturer/photo-estimated values and provenance
  distinct. Asker C, Shore A, BR/old breathability, SA absorption and energy return
  are different scales. Current internal width ≠ old-method width/platform width.
  Brand size conversions ≠ stock. Photo-derived dimensions use a 300 mm reference.
- CLIP stage 1 uses `openai/clip-vit-base-patch32` at revision
  `3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268`, recipe `rad-shoe-clip-v1`; model key
  `eeaaff8590188a20ac6d11a7268f0805284cfc928365ea95d9ab3923cb57770b`.
  `embedding_models` records this descriptor; `product_embeddings` is keyed by
  `(shoe_id, model_key, modality)`, stores normalized `vector(512)`, content hash,
  timestamps and provenance. Other dimensions require a schema change. No ANN index.
  One canonical `summary.image_url` per shoe is embedded, not gallery charts or all
  variant photos; no inferred colorway mapping. English sourced attributes/pros/cons
  and all DB measurements retain units/origins/method context, with unknowns absent.
  Token payloads are split losslessly into ≤77-token contexts with repeated identity;
  normalized chunk means yield one normalized text vector. **12443** chunks processed.
  Image/text vectors remain separate; numeric precision/conditions belong in SQL,
  and CLIP Persian query quality/retrieval weights have not been evaluated.
- `python -m app.embeddings` plans without downloads/writes; `--apply`/`make embeddings`
  explicitly computes/commits bounded batches; `--status`/`make embeddings-status`
  reads stored coverage without loading CLIP. The worker loads heavy packages lazily,
  uses MPS automatically on this workstation (CPU/CUDA options exist), with no remote
  inference API. Public pinned weights load with token=False/trust_remote_code=False.
  `.local/embeddings/` holds private model/photo caches, reports and hashes. Cached
  observations are not fresh downloads. Unchanged runs skip inference; failed photo
  runs are partial/exit 2 and retry missing work. Fatal interruptions preserve earlier
  batches; an advisory lock prevents duplicate CLI writers. `--refresh-images` checks
  same-URL image updates. Catalog imports don't auto-refresh/invalidate vectors;
  stored coverage isn't a stale-input audit. Rerun after changes and check hashes
  before future retrieval uses them. Full details: `docs/embeddings.md`.
- DB normalized tables include `shoes`, `measurements`, `variants`, `source_products`,
  `offer_listings`, immutable `offer_observations`, refresh watermarks, rejections,
  `exchange_rates` and private `source_payloads`; legacy `offers` remains an archive.
  Imports are atomic/idempotent and preserve records owned by other feeds.
- CSV working copy: ignored `.local/imports/shoe-store-links.csv`; original remains
  with its provider. **7557** rows → **7551** accepted (**176** Iran, **7375** foreign),
  **277** unpriced; six ambiguous rows sharing purchase URLs across different models
  are quarantined. Earlier feeds' **4824** offers remain. See `docs/store-links.md`.
- New 2026-11-26 crawl packages stay outside Git, originally under Downloads in
  `STORE-2026-11-26/`. Input `review.csv` is an unapproved mapping form; sibling
  `listings.jsonl` supplies actual prices/observations. Completed copies live at
  `.local/domestic-crawls/reviews/STORE.csv`. Of 3213 rows, **641** were imported:
  Mahabad Katoni 74, NP Style 85, Padoon 46, Red Kicks 397, Safir Sport 39; 195 models,
  270 shoe/store pairs. **2572** pending rows are not automatically approved.
  Kafshesport/Pelaza require unresolved product-level originality evidence; Xtep has
  no matching canonical brand/models. Ambiguous editions/codes and zero/test/range
  prices also remain pending. Existing data and original input hashes were preserved.
- Additional `allsport-2026-11-27/` package has **6727** unapproved rows: **5994**
  explicitly unavailable, **733** unknown stock, **725** positive toman prices.
  **Zero** were admitted as purchase offers. The full private pending review copy
  is `.local/domestic-crawls/reviews/allsport.csv`; one source row (9243) has no title.
  Ten candidate product pages explicitly label quality `تولید داخل`; their attachment
  to original branded canonical models remains unresolved. Do not generalize this
  to every product or mistake `Adidas Originals`/`طرح اصلی` for proof of originality.
  Allsport has ID-bearing PrestaShop URLs, not Woo `/product/` paths. Adapter guards
  reject source conflicts, unavailable/unknown Allsport stock, child collection 125
  and missing product-originality evidence. Across nine packages **9299** remain pending.
- User explicitly requires **inventory located inside Iran**, excluding Iranian
  order-from-abroad intermediaries. Research added **54** links: PL Kicks 21,
  Mahabad Running 24, Colobis 5, Fandug 4, with exact reviewed hosts. Primary page
  stock/price and domestic dispatch evidence are captured privately. Mahabad Running
  HTML discounted prices differed from its public Store API; primary visible prices
  were used, with original page observation times. Six questionable generation,
  GTX/width/vintage candidates were excluded. No metrics/color/size inventory added.
  `.local/iran-coverage/` contains approved CSV/audit, baseline, dry-run/apply reports,
  public evidence and API/UI verification. Reimport uses existing `store_links`
  identities; don't route these 54 through the crawl adapter. Prior **13016** offers
  were unchanged; repeat import added no offers/history (observations **17809**).
  Fresh verified backup: `.local/backups/before-domestic-crawls-20261127T102231Z.dump`.
- Crawl adapter CLI: `python -m app.importers.domestic_crawls ORIGINAL_REVIEW_PATH...`
  using the venv, with `--reviews-dir .local/domestic-crawls/reviews`; default executes
  and rolls back real service validation, `--apply` persists. Use this adapter for
  subsequent snapshots: stable listing `crawl:PRODUCT_ID`, mapping
  `crawl:STORE:PRODUCT_ID` within `ShoeStoreLinks`; do not double-import the same crawl
  via older loaders/generic CSV. No schema/dependency change. Reports/backup remain
  ignored/private. Detailed source guards and reproducible commands:
  `docs/domestic-crawls.md`. Neither input scripts nor fuzzy candidates are executed
  as approval logic. No color/size inventory or independent authenticity is inferred.
- Exact product mapping, source/listing IDs and reviewed HTTPS host allowlists are
  mandatory. `backend/app/content/store-retailers.json`, `core/commerce.py`,
  `schemas/offers.py` and `services/offers.py` govern ingestion. Feed rows cannot
  approve their own domains. Conflicting/unmatched rows stay out of purchase results.
- Decimal prices preserve original amount/currency. IRT means toman; IRR ÷ 10.
  Foreign USD/EUR/GBP/AUD use cached **TGJU free-market** quotes with source URL,
  retrieval time, original provider time label and stale state. No fixed/guessed
  fallback, fabricated timestamp, taxes/customs/shipping or USDT substitution.
  Refresh preserves last good rates on failure; default refresh 3600s/stale 24h.
- Stock observations expire after `OFFER_TTL_HOURS` (24 by default). Import time is
  not a fresh stock check; snapshots never become live verified stock. Exact
  size/width filters must match the same explicit inventory row. Missing offers are
  retired only for explicitly complete, clean, correctly dated source/shoe snapshots.
- Public endpoints: `/api/catalog`, `/facets`, `/taxonomy`, `/shoes/{slug}`,
  `/shoes/{slug}/offers`, `/compare`, `/finder`, `/finder/brands`, `/featured`,
  `/presentation`, `/shoes/{slug}/scores` (all suffixes use the `/api` prefix).
  Offer pagination max 48; detail embeds at most 20; featured/compare/scores omit
  offers. Catalog price filters mean USD MSRP; offer filters need explicit currency,
  except sourced `price_toman` sorting. Do not silently change those semantics.

## Store quality and coverage — 2026-12-05

- Migration011 adds append-only `OfferQualityEvidence`, independently of feed-owned
  stock/price/history and canonical measurements. `schemas/core/services/repositories`
  `offer_quality.py`, importer `offer_quality.py`/`quality_pages.py`, frontend
  `OfferQuality.tsx` and `docs/offer-quality.md` implement per-listing seller claims,
  quote/source/capture time, original/master/high-copy/other/unknown/conflict and
  explicitly stated manufacturing country. Seller market and price never prove origin.
  Newer unknown clears old claims; equal-time contradictions reject; unchanged
  source URL/identity and explicit product statements are required. No authentication
  certificate, fake confidence or replica lab-performance equivalence is displayed.
- Initial audit fetched1/871; network retry fetched806, failed9 attempts and skipped56
  after retailer failures.402 explicit claims reused previously reviewed identities
  only after exact current-heading/URL equality (396 RedKicks,5 PLKicks,1 Nikooshoes).
  247 unchanged-title pages had no recognized declaration;157 headings changed/missing
  require identity review. This is scoped extraction, not full manual review of806 pages.
- Five fresh Katoniify links added for3 previously uncovered models: NB990v6
  (M990GL6/M990BK6/U990TN6),993(MR993GL),237(MS237BO). Primary pages confirmed IRT,
  in-stock purchasable variations and domestic storefront; no exact catalog color/size
  inventory was invented. At the2026-12-04 checkpoint, quality covered407 distinct listings:
  406 seller-originality claims and1 unknown,408 historical captures. Unreviewed and
  inaccessible listings remain unknown. `.local/offer-quality/` holds private raw
  pages/reviews/reports; none tracked. Pre011 private DB backup completed (38,463,229B).
- Explicit-click POST `/api/shoes/{slug}/offers/{key}/quality-estimate` uses existing
  origin/SQL identity/quota/concurrency/token controls and shared fingerprinted Metis
  adapter; <=1 call, unknown allowed. Fresh listing/FX and historical USD MSRP required;
  stale/missing data abstains without inference. Hypotheses never overwrite evidence,
  invent countries or certify originality. No paid calls/live quality verified here.
- Domestic crawl default still rejects copies. New explicit
  `--allow-reviewed-replicas` requires individually reviewed product statement/URL,
  explicit domestic stock, exact identities and no conflicting original marker;
  records quality evidence transactionally. No pending dataset batch was auto-approved.
- 2026-12-05 expansion:104 public Store API pages across15 attempted stores yielded
  9955 stock-claim rows; endpoints/caps left some sources incomplete. Candidates were
  manually checked;52 links from9 merchants gave28 models their first Iranian link.
  New hosts Noorafit/Original Rahrow/Sin Sneakers were reviewed and registered. Current
  snapshots are private in `.local/domestic-expansion-2026-12-05/`; no unresolved
  dataset batch was auto-approved. Primary in-stock/purchasable variations and explicit
  IRT units required; Zion4 uses primary-page price where API differs. Ambiguous
  Vegan/CS/EP/Made-in-USA editions stayed out. See dated doc for scope and exclusions.
  Quality:1 new seller-originality claim/51 unknown, with country independent of grade;
  460 historical captures total. New literal origin phrase «محصول کشور ویتنام» has a
  manual expected-output test; no original/high-copy grade inferred from that phrase.
- No-domestic UI card appears when API domestic count is0 and switches to real foreign
  listings; foreign prices, availability and expiry are preserved. All1167 models have
  existing foreign CSV links; no fake or forced-out-of-stock offers added. Both-market
  empty state has no purchase link. API counts remain independent of pagination.
- Import safety: actual rolled-back dry run passed, then private backup38,609,791B and
  archive catalog validation (not full restore), atomic offers+quality apply52/0 and
  unchanged repeat apply. All13075 previous offer fingerprints and catalog counts were
  preserved; no embeddings regenerated. Current13127 offers/17866 offer observations/
  460 quality captures; all52 new rows checked through real API and correct redirects.
- Fresh checks:585 backend/58.60s,42 frontend unit tests and4 mocked desktop/mobile
  browser journeys/6.7s pass. Existing Detail copy guard caught technical empty-state
  wording; copy corrected without weakening it. Ruff/mypy110/ESLint/types/architecture/
  secrets/build pass (existing3D chunk warning). Auto-worker free regression116/116,
  run4cad5f91-143d-41f6-9160-e1d380d5eab3,gatepass/0calls/tokens; not live model accuracy.
- User explicitly authorized existing API use and paid worker processing on2026-12-05;
  this resolves the prior missing-permission rejection. Main API PID21536 now has
  `EVALUATION_WORKER_ENABLED=true`, existing configured Metis/gpt-6-luna and unchanged
  per-run max_calls/quotas. Queue was empty before restart; startup free job completed.
  No paid inference was invoked by this delivery. Frontend5173 active; temporary test
  servers stopped after verification. Code/data remain local; no new commit/push authorized.

## Admin analytics and privacy boundary

- Apply migration 004. CLI `python -m app.admin --username NAME` prompts privately;
  `--generate-password` writes ignored owner-only `.local/admin-access.json` and
  refuses overwrite. Never print or commit its contents. Accounts have no public
  signup. Read `docs/admin-panel.md` before extending this module.
- `core/admin_auth.py`, `api/admin.py`, `models/admin.py`, `repositories/analytics.py`
  and `services/analytics.py` under `backend/app/` own authentication/reporting.
  Salted PBKDF2 (600k), hashed opaque revocable sessions (default 12h), HttpOnly
  SameSite Strict cookies, persistent login throttling, origin/CSRF checks and
  no-store responses. Production HTTPS requires `ADMIN_COOKIE_SECURE=true`.
- A view requires ≥50% of a store row visible continuously for 1 second in a visible
  tab (`frontend/src/lib/storeTracking.ts`). A purchase-intent click navigates via
  `/api/out/{shoe_id}/{offer_key}`; server resolves/validates the destination, never
  trusts a URL query. Telemetry failure must not block valid navigation.
- Random anonymous browser cookie; only hash is stored. Unique viewer/clicker per
  shoe × source retailer across the selected date window, not sums of daily uniques.
  Click also creates the corresponding view. Dates use Asia/Tehran, inclusive
  Gregorian inputs, max one year. Counts identify browsers, not people or purchases.
  Admin visits, DNT/GPC, prefetch/subresource requests are excluded. No historical
  traffic is fabricated; no customer IP/UA is retained in analytics.
- APIs: `/api/admin/{login,session,logout,analytics/stores}` and public qualified
  `/api/analytics/store-impressions`. Reports require server-side admin auth.
- General Playwright requests send DNT=1. Admin e2e deliberately uses a separate
  DNT=0 test visitor and records hashes in ignored `.local/admin-e2e-visitors.json`.
  After such tests clean only those exact synthetic visitors, never real traffic.

## Running, testing and deployment

For a fresh checkout: create `.venv`; install `requirements.lock`, then
`pip install --no-deps -e .` using `.venv/bin/python -m pip`; run
`npm --prefix frontend ci`. Copy `.env.example` only if `.env` does not exist.
Never overwrite another developer's private environment. Full setup: `docs/setup.md`.
Install pgvector on the DB server before migration 005 (Python adapter alone is not
enough). Optional offline inference also needs `requirements-embeddings.lock`.
Local verified worker: torch 2.15.0, Transformers 4.57.6, Pillow 12.3.0, Apple MPS.
Homebrew install failed on an unrelated untrusted MongoDB tap; no tap trust changed.
Official pgvector tag v0.8.7 was compiled from ignored `.local/pgvector-src` using
the active Xcode SDK because PGXS referenced an absent older SDK. Extension installed
for Homebrew PostgreSQL 18.6; migration 005 applied after verified private backup.

Existing workstation cluster is `.local/postgres`, port **55432**:

```sh
# Only if the existing project cluster is stopped; do not reinitialize it.
pg_ctl -D .local/postgres -l .local/postgres.log -o '-p 55432 -h 127.0.0.1 -k /tmp' start
make migrate
make backend   # foreground terminal: http://127.0.0.1:8000
make frontend  # separate terminal: http://127.0.0.1:5173
```

Check ports/processes before starting duplicates. Reboot stops dev services; a
connection-refused browser page usually needs restarting them, not reimporting data.
`/api/health` is liveness; `/api/ready` checks nonempty catalog; `/api/docs` is dev only.
For first provision, import explicitly: `python -m app.importers.catalog` using the
venv, then `make rates`, `make import-stores` with private inputs. Do not reimport
merely to restart the application. Back up before schema/data changes.

Environment names: `DATABASE_URL`, `DATA_DIR`, `CORS_ORIGINS`, `ENVIRONMENT`,
`API_PROXY_TARGET`, `RATE_LIMIT_BACKEND`, `OFFER_TTL_HOURS`, `RETAILER_DOMAINS`,
`FX_AUTO_REFRESH`, `FX_REFRESH_SECONDS`, `FX_STALE_HOURS`, `ADMIN_COOKIE_SECURE`,
`ADMIN_SESSION_HOURS`, optional reference-price pair `REFERENCE_USD_TOMAN` /
`REFERENCE_RATE_AT`, the three Vite switches above, and Compose `POSTGRES_PASSWORD`.
`API_KEY_21ST` is a private development-tool credential, never Vite/runtime content.
`docs/tooling.md` explains the optional project-local 21st setup. No global change
is needed for memory; installed `.agents/` vendor skills are ignored.

```sh
make lint                              # Ruff, mypy, ESLint, TypeScript
.venv/bin/pytest -q                    # real PostgreSQL isolated test schemas
make embeddings-status                # stored image/text coverage, no inference
# Install optional worker deps first; explicit source/model refresh:
make embeddings
npm --prefix frontend run test -- --maxWorkers=2
make build
# Browser install once; e2e requires running frontend/backend and populated data:
cd frontend
PLAYWRIGHT_BROWSERS_PATH=../.local/playwright npm exec -- playwright install chromium
npm run test:e2e -- e2e/stores.spec.ts --project=desktop --project=mobile
```

Tests: `backend/tests/`, `frontend/src/**/*.test.*`, `frontend/e2e/`; Playwright
projects desktop/tablet/mobile. Admin e2e additionally needs private local account
setup and skips if credentials file is absent. `make test` runs backend, unit and
the full browser suite; it is not an offline smoke check. `TEST_DATABASE_URL` may
target a dedicated DB with schema creation/pg_trgm privileges. Never remove schema
isolation assertions in `backend/tests/conftest.py`.

CI (`.github/workflows/ci.yml`) runs backend migration/lint/mypy/pytest and free
contract evaluations/report artifacts with pgvector PostgreSQL
and frontend lint/typecheck/unit/build; **not browser tests**. Compose configuration
exists (app on loopback 8080, private DB/backend, explicit importer tools, persistent
volume); DB image now `pgvector/pgvector:0.8.7-pg18`. Existing former Alpine-image
volumes require a reviewed logical backup/restore into a separate compatible volume;
don't blindly switch or delete them. Container/nginx execution is **not verified** on this workstation. Do not
expose the backend directly in proxy rate-limit mode. See `docs/commerce-backend.md`.

## Validation evidence and limitations

Current AI verification is consolidated in the final reliability section below.
Historical checks and detailed deliveries live in Git and `docs/{verification,
admin-panel,domestic-crawls,iran-coverage}.md`, `docs/glass-studio/` and `docs/3d-intro/`.
Earlier reports can contain obsolete branch/count/pre-GLB claims; source/newer docs win.
Retained limitations: approximate reconstructed 3D geometry, external photo CDN,
snapshot prices/stock, no exact supplied-CSV size/color inventory, no order/payment
confirmation. The existing large Three.js build warning remains. Physical-device,
Docker/nginx and public deployment operation are not verified here.

## Pending work and handoff

New machines need private snapshots/reviewed mappings or a DB backup separately;
Git is not a copy of the local database, downloaded models or embeddings. Preserve
reviewed641 crawl/54 discovery links plus5 Katoniify and52 new reviewed links;9299
unapproved rows remain pending and788 models still lack Iranian coverage at the current checkpoint. Never infer stock/size/color
or bulk-approve unresolved rows. Catalog stays lexical; /finder has three search modes.
Remaining external work: human-held-out relevance/fit and heuristic calibration,
production-scale/provider load, Docker/nginx/HTTPS and physical-device checks.
AI budgets/logging/retention and isolated load tests are now implemented; do not
re-plan them as missing. Jev remains exploratory with no approved integration contract.
These recommendations are not approval for new implementation/publication.

## Agent observability and manual eval audit — 2026-12-04

Current user decision: defer LangSmith integration to avoid extra account setup,
service cost and operational complexity. The subsequent integration request reached
research only; no adapter, dependency, credential/configuration or external export
was added. Continue with the existing local admin observability unless the user
explicitly requests resuming an external integration. This does not remove LangChain,
LangGraph or the existing transitive LangSmith package used to disable native tracing.

Follow-up staged delivery (same date): plan/goals/gates are in
`docs/observability-roadmap.md`. Initial baseline evidence below remains historical.
- Stage1 reproduced4 red recording issues (cancelled nested spans/provider tagged
  success, invented500 before response start, lazy fingerprint). Fixed;75 scoped
  tests pass. Cancellation propagates and is excluded from completed availability/
  latency; does not promise underlying synchronous provider work stops or is unbilled.
- Stage2 adds independent per-stage counts, error categories, completed-time p50/p95
  and representative trace links, without summing nested timings. Default current
  scope matches code/model/prompt/options exactly; explicit all-version scope retains
  history. Initial2 red diagnostics tests fixed,70 scoped pass; final review reproduced
  same-code/model-options mixing, then23 scoped SQL/store tests passed after repair.
- Stage3: pure `services/observability_alerts.py` evaluates8 ratio+3 latency+1
  process-local collector checks, exact integer ratios, thresholds/minima, insufficient/
  unavailable states and explicit in-panel-only actions. No external notifications,
  dependency/schema change or production monitoring claim. Metric/policy versionsv2.
  Handwritten `content/observability/contracts-v2.json` extends unchangedv1 with27
  new cases:67/67,0calls. Independent human review still pending. Grader exceptions
  become failed cases with class only; no false pass or lost remaining results.
- Stage4 adds runtime-version selector, policy verdicts, stage evidence table, trace
  links/version/cancellation labels in `Observability{,Diagnostics}.tsx`. Full initial
  run538 backend/38 frontend passed; final filter refinement has23 scoped pass and
  final full backend539 passed/58.03s. Final12 desktop/mobile eval/observability browser
  journeys passed/18.1s, lint/mypy104/types/build/architecture/secrets pass (existing3D
  chunk warning). Browser GET assertion was corrected for StrictMode repeated reads;
  all gold/actual-UI behaviour checks retained. No paid calls or synthetic visitor
  writes this follow-up. Prior edits/staging preserved; subsequent publication
  authorization is limited to this completed batch and recorded above.
- Fresh free shoe eval7ff1cdd0-001f-402b-904f-eab08ebbbc07:116/116,score100/gatepass,
  calls/tokens/cost0, wall13.6325s, targetp50 4.75ms/p95 484.83ms, source86ff2571.
  These are contract timings, not LLM latency. Saved current67/67 metric check;
  old40-case snapshots remain. Final backend restarted on source86ff2571; actual protected API/sign-in verified
 12 policy checks/67 cases/current gold with0 JS errors and no mobile overflow.
 Health/ready/doctor-db confirm schema010 and1167 shoes. Desktop/mobile screenshots
 visually checked; no new model calls or visitor traffic. Public evidence summary:
 `docs/observability-validation-2026-12-04.json`. Next evidence gate: real opt-in
 traffic/SLO calibration, separately budgeted live eval and eventual independent
 collector/export/alert delivery after deployment context exists. No live quality claim.

- Initial observability baseline was local and unpublished before the later explicit
  Dec4 batch authorization recorded above. Fresh task-start
  fetch confirmed clean worktree/staging and0/0 at bf2d828; later fetch remains0/0.
  No paid API or publication authorization was requested/used for this task.
- Protected `/admin?section=observability`: real/synthetic modes, time/operation/
  outcome filters, paged root traces, nested span waterfall, parent/child explanation
  links and eval-case links (including errors). Public metrics exclude eval traces;
  synthetic preview never writes traffic. Standalone metric tests are not model accuracy.
- Forward migration010 adds `ai_traces` and `observability_evaluations`; applied to
  existing local DB after checking009→010 chain. `make doctor-db` confirms head010,
  1167 shoes, pgvector0.8.7; `alembic check` reports no pending schema operations.
  No catalog/vector reimport/re-embedding, new dependency or changed model/prompt/ranking.
- Core trace collection is bounded128 spans/events and100KB, approved primitive
  attributes only; no raw messages/prompts/model output/cookies/visitor identifiers.
  Independent PG pool2/no overflow,250ms pool wait,2s connect,200ms lock/750ms statement
  bounds; fail-open post-response persistence. Default7-day retention (1–30) hidden
  on read and cleaned by existing bounded scheduled cleanup. Stdout diagnostics and
  persistent collection have separate switches. No OTel SDK/OTLP or external export.
- Explicit n/d/null SLIs: technical availability, retrieval yield, RAG validator
  acceptance/fallback, admission rejection, recorded-trace integrity, token coverage,
  provider success and intent validator acceptance. Graph step count/mean/p95 and
  outcome distribution are diagnostics, not user task success. Separate operation
  p50/p95; explanation HTTP timing includes polls, TTFT unmeasured. Initial numeric
  targets/min30 are project policy, not industry thresholds/significance/SLA. More
  than5000 rows suppresses aggregate score rather than publishing a subset. Persistence
  health counters cover current process only. Cost is timestamped tariff estimate,
  unknown usage stays unknown; small charges retain10 decimals, not wallet claims.
- `content/observability/contracts-v1.json`:40 explicit handwritten input/expected/
  rationale contracts, fixed before running;40/40 passed,0 model calls. Admin shows
  expected/actual/criterion/history and fingerprints; empty/unscored/duplicate gold
  cannot pass. All227 existing v6.1 shoe input/expected contracts were manually read
  for engineering review; their labels/history are unchanged. Static semantic gold
  differs from independent SQL/source references frozen per run. This Codex review
  is **not independent human labelling**; human review stays pending. No new live
  accuracy claim. Do not generate reference labels from system output or loosen gold.
- Model quality card requires latest whole-suite all-target/all-profile execution,
  complete exact case population and matching source/evaluator/suite/model/options/
  prompt/score/corpus. Focused pass cannot hide full fail; newer incomplete full run
  supersedes old success and has no current score. Eval traces are owner-protected
  admin data; job lineage comes from server-owned payload after owner/kind checks.
- Fresh final backend run:502 passed/63.79s; frontend unit38 passed; scoped78
  eval/judge/store tests passed. Final12 desktop/mobile admin/eval/observability browser
  journeys passed/32.1s. Original admin traffic tests use existing local login and
  record synthetic visitors; only this task’s10 synthetic traffic rows were removed
  using its2 exact test markers, preserving actual visitor data. New observability/
  eval UI tests mock APIs and never call inference.
  `make eval-offline`:116/116,score100/gatepass,0 calls/tokens/cost, target p50 4.99ms/
  p95 396.36ms,wall12.392s; run d338e28e-d920-42c5-8b74-a43f894648a2, source3249d5bd.
  These are free contract timings, not live LLM latency.40 metric contracts passed;
  all9 actual definitions and trace details visually inspected on desktop/mobile,
  with no JS errors or page overflow. Ruff/mypy103/ESLint/types/
  architecture/secrets/diff/build passed (existing3D chunk warning). No live API calls.
- Docs: `docs/agent-observability.md`, index, development harness, eval guide. Final backend restarted on code3249d5bd with evaluation worker enabled, empty
  queue verified and automatic startup contract disabled for this process; frontend
  remains5173. Current40/40 metric check saved in local DB. Actual protected admin sign-in and
  real endpoint rendering verified9 KPIs/40 cases/current gold with0 JS errors;
  logout completed. Final health/ready/doctor-db confirm running1167-shoe catalog
  and migration010. Public load/monitoring/
  alerting and independent relevance labels remain future work. No Git commit/push without new authorization.

## Recent significant changes

Use public Git history for detailed history and attribution. Published retail
and finder deliveries: cdc7882/b362876; last published category fix: b4dba65.
The current uncommitted extension and actual checks are consolidated below.

## Shared search/recommendation engine v2 — 2026-11-27

Contract: `docs/hybrid-search.md`; shared service `services/recommendations.py`.
POST /api/search accepts optional q(max1800), hard brand/category/weight/drop intervals
with exclusive flags and9 soft criteria/priorities. Manual criteria remain typed,
not concatenated prose. Empty fields are neutral. Unknown/estimated measurements
cannot satisfy hard lab/manufacturer bounds. SQL precedes exact eligible-ID vector
scoring, with final SQL/hash revalidation and canonical ID deduplication.
Numeric constraints intersect; manual soft choices take priority; conflicting needs
block or require review, never silent relaxation. Preference Match Score is0–100,
missing data retains its denominator and coverage stays separate. Rank combines
preferences.8/semantic.15/lexical.05 (without preferences .7/.3); current channel
weights/text model and v4 version are described below. Stable deterministic ties.
Manual search never calls LLM/vector inference; text-only intent failure returns no
unverified results, hybrid manual-only fallback is explicit. Legacy filter fields
are restricted and validated; catalog endpoints are unchanged. /api/finder remains
for compatibility, /semantic-search redirects to /finder. Historical evaluator
`scripts/evaluate_search.py` and `repositories/search.py` remain baselines.

## My Shoe frontend redesign — 2026-11-27

`pages/Finder.tsx` and `components/finder/`: advanced/manual, guided AI advisor,
and hybrid mode cards share drafts but submit only active-mode fields.9 existing
ShoeCards/details/comparison tray; manual has no why-recommended block, all scores
use isolated LTR fractions and data coverage is hidden. Hybrid has manual inputs
at right/text at left, mobile stacking/collapsible filters. Empty/conflict/provider
failure is explicit. Advisor now has result Q&A and deferred explanations below cards.
Preserve RTL/Latin digits, focus, native controls, reduced motion and contained layout.
Current checks are consolidated below; use Git for historical redesign iterations.

Advisor chat UI refreshed locally on2026-12-02 (`AdvisorWorkspace.tsx`, `advisor.css`),
using frontend-design/ui-ux-pro-max guidance and existing Glass Studio tokens/fonts.
Reproduced RTL-reversed message alignment and blocked page wheel scrolling before
the fix. Transcript now uses natural document scrolling (no inner max-height/overflow
or overscroll containment); physical LTR row layout puts users right/advisor left,
while message text retains automatic Persian/English direction. Distinct bubbles,
speaker icons, compact welcome/example chips and a72–180px growing composer replace
the large form. Pending sends appear immediately with an explicit unconfirmed label
and advisor waiting indicator. Composer clears on send and restores the exact local
draft on failure (including422), with no automatic paid retry. `AdvisorReply.tsx`
reveals only the newest successful assistant reply word by word after a160ms handoff,
bounded below2s; this is client presentation of validated text, NOT provider streaming.
Full-answer skip and reduced-motion immediate display are supported; historical
messages/reset never replay. Word grouping preserves Persian ZWNJ/marks/emoji and
whitespace; accessible full text is separate from the aria-hidden changing words.
Timers clean up on skip/unmount. Review/questions/followups and focus wait until reveal
finishes; ranking/results and request/version/idempotency behavior remain unchanged.
No provider, graph, prompt, ranking, API/schema or dependency changes in this UI task.
`e2e/advisor-chat.spec.ts` uses synthetic responses for alignment/overflow, page wheel,
examples, pending send, multiline/Ctrl+Enter, review, fast replies, skip and reduced
motion. Fresh18/18 chat+error browser journeys passed across desktop/tablet/mobile
(17.8s);36 frontend unit tests passed including4 new reveal/timer/accessibility controls,
ESLint/types/production build passed (existing3D chunk warning). Architecture/secrets
and diff checks passed; desktop/mobile screenshots visually reviewed in ignored
`.local/advisor-ui-20261202/`. No paid model calls or backend retest for this UI-only
change. Prior edits/staging preserved; subsequently published with the explicitly
approved2026-12-02 batch listed in the repository checkpoint.

Price screenshot repair (same date): actual search schema/SQL still has NO price
filter. `advisor_graph.decide` now explains that limitation for conservatively
recognized price-only unsupported clauses (`intent_evidence.price_only_requirement`)
and offers explicit "ادامه بدون فیلتر قیمت"; price constraints remain blocking until
consent. This is clearer limitation handling, NOT budget filtering or cheaper ranking.
Exact yes/continue replies to this specific question use the existing omission action
without another model call; negative/qualified replies follow normal interpretation.
Unknown/mixed medical, size/stock, brand or measurement clauses keep the generic guard.
No other hard/soft criteria are relaxed, and search still needs normal review/confirm.
Frontend renders question text only once in the chat (choices remain a labelled group),
translates all11 canonical category slugs and known legacy English low-price phrases,
and never hides mixed unknown clauses. Old saved assistant messages are historical;
the new price wording applies on a new turn, without editing stored sessions.
Fresh66 scoped backend tests passed/7.98s,38 frontend unit tests passed,21 synthetic
chat/error desktop/tablet/mobile journeys passed/22.7s. `make eval-offline`:116/116,
score100/gatepass,0calls/tokens/cost; gold/dataset/history unchanged. Ruff, canonical
`mypy backend/app`96files, ESLint/types/build, architecture/secrets/diff checks passed
(existing3D chunk warning). An additional, out-of-scope `mypy backend` attempt reported
134 errors in11 files including tests; canonical Makefile scope excludes these tests;
no unrelated typing cleanup. No live model verification/claim, DB/schema/vector or
dependency changes. Prior edits/staging preserved; subsequently published in the
approved2026-12-02 batch listed in the repository checkpoint.

## Search model configuration — 2026-11-27

User-selected Metis model is gpt-6-luna. Common `llm.py` uses completion tokens4000,
reasoning low,15s timeout,0 retries; legacy models retain compatible options. No automatic
switch to a different model. Private METIS_API_KEY stays backend-only; never inspect,
print or document its value. Actual-current evaluation results are linked below.

## Last published delivery checkpoint — 2026-11-27

Published source commits cdc7882 (retailers), b362876 (finder/Luna/scores), b4dba65
(category navigation) have established attribution. Top category buttons replace the
selection; sidebar retains OR multi-selection; sort/other filters persist. Dedicated
browser regression covers reclick, all-shoes, sidebar, history and overflow.
Publication approval was ONLY for that completed batch. Current task has NO commit/
push authorization. Fresh fetch/check actual HEAD/upstream before any future publication.

## Reliable RAG and retrieval — five-stage delivery (2026-11-28 → 29)

Fresh local validation repair (2026-12-02): screenshot reported advisor503 for an
ordinary running request phrased "خیلی سنگین نباشه". Content-free logs proved provider
success followed by intent ValueError; one explicitly budgeted diagnostic call captured
`preferences.weight=light` with that exact evidence and reproduced "Preference contradicts
source evidence". `services/search_intent.py` now recognizes complete inverse-weight
phrases (Persian with spaces/ZWNJ, "not [too] heavy") as light preference evidence.
The whole compound is matched so outer/double negation still rejects it; no invented
weight bounds or bypass of source/numeric/medical guards. No prompt/ranking/schema/UI/
dependency/catalog/vector changes.12 regression cases in `tests/test_recommendations.py`
cover5 accepted variants,6 invalid/opposite/outer-negated controls, and real advisor HTTP
flow with one fake structured call and saved light preference. Before fix5 tests failed;
afterwards84 targeted passed/6.18s, final recommendation suite43 passed/2.60s, complete
backend352 passed/43.34s. Ruff/mypy96/architecture/secrets/diff checks passed; free
contract76/76,100/gatepass,0calls (private report `.local/advisor-validation-20261202/`).
User authorized max5 actual provider admissions:1 before failed,3 direct after succeeded,
then running HTTP first-turn after succeeded200/review (4 post-fix successes, not a
full live-suite score).5/5 spent,16820 input/982 output tokens; frozen-tariff estimate
USD0.001059344,1 uncached assumption, no wallet-debit confirmation. No retries/remaining
paid budget. Observed existing limitation: "preferably adidas" sometimes remains semantic
and sometimes becomes hard brand; this narrow validation repair does not solve soft-brand
modeling or the separate hiking/size defect. Runtime backend8000/frontend5173 and1167-shoe
readiness were healthy after startup; source autoreload active, process state transient.
Started clean on83f0153; fresh fetch0/0. Current repair+tests+MEMORY are LOCAL uncommitted;
no new commit/push authorization for this screenshot task. Preserve those edits.


User authorized implementing all five stages with tests: correctness, retrieval/ranking,
performance/shared LLM, real evaluation and production controls. Implemented locally;
no commit or push authorized/performed. Preserve all earlier uncommitted advisor work.
Fresh final fetch:0 ahead/behind at b4dba65; staging untouched/empty. Attribution for any
future authorized commit must come from public Git history, per AGENTS.md.

Current contract: `docs/ai-reliability.md`; `docs/agentic-rag.md` and
`docs/conversational-advisor.md` retain historical implementation/measurements and
link to the newer contract. Main map:

- `schemas/advisor_state.py`: Pydantic schema3, typed needs/results/references and
  complete current/one prior snapshots. `services/intent_evidence.py`,
  `search_intent.py`: literal spans, actual category meaning, numeric directions,
  negative brand/activity/soft needs, mandatory medical omissions. Conflict resolution
  changes only conflicting dimensions; unrelated hard limits and soft needs survive.
- `services/advisor_references.py`: deterministic Persian/English ordinals, full names,
  current/previous scope and pending clarification attributes. Mixed/ambiguous references
  clarify. Size wishes remain unverified purchase requirements; strict stock/medical
  promises never become invented model data. Existing activity/review/confirm flow stays.
- `advisor_graph.py`: seven-node bounded LangGraph workflow; no autonomous tool/SQL loop
  or per-node checkpointer. `rag_context.py`: current real measurements, original units/
  provenance, unknowns, source hashes and recomputed snapshot score/explanation checks.
  `rag_generation.py`: exact allowed claim wording, mandatory limitations and ranked
  coverage; invalid/failed evidence/context/generation never discards already valid cards.
  SQL savepoint protects direct/non-HTTP callers; production reads are released before
  provider waits. Numeric answers/comparisons/why-not are deterministic verified facts.
- `llm.py`: the ONLY ChatOpenAI constructor/adapter (intent, follow-up, generation).
  LangChain structured JSON/Pydantic,15s timeout,0 automatic paid retries, tracing off,
  48k-character payload cap, actual token metadata. Bounded128-entry intent and query
  caches; no model/embedding downloads in an HTTP request.
- `embeddings/text.py`: pinned `intfloat/multilingual-e5-small` revision614241f...,
 384D masked mean/L2, query/passage prefixes, compact identity/activity and9 technical
  metrics with units/origins. Download verifies public weights SHA256, handles the
  standard position buffer, saves FP16 locally with descriptor; pooling is float32.
  `--prepare-model` is explicit download; `--apply` is resumable incremental generation;
  default is plan-only. Final local model `.local/embeddings/e5`~246MiB, ignored.
  Runtime and worker reuse the same recipe. Migrations007–008 are applied locally:
  independent `product_text_embeddings` plus model descriptor; original CLIP untouched.
  Current E5 key6389ceb89e236191d4505b239c126281ea0dd88e73219132ef5b8a131155c97b.
- `repositories/recommendations.py`, `recommendations.py`, `recommendation_scoring.py`:
  SQL hard eligibility first, fresh exact cosine in the proper vector space, then
  deterministic engineering preferences/lexical ranking. Technical needs INCLUDING
  hard numeric limits use text1/image0; appearance-only .25/.75; general .8/.2.
  E5 unavailable/stale coverage is explicit; a failed optional CLIP channel retains
  successful E5 scores. Similar anchors keep512D CLIP space; no cross-space averaging.
  Scoring version v4-query-aware; Match Score remains a heuristic, never fit probability.
  `clip.py` resolves the pinned local snapshot directly for truly offline runtime.
- `models/ai.py`, `ai_jobs.py`, `api/explanations.py`, `ai_identity.py`: cookie-owned
  expiring1h explanation jobs. Browser sends defer_explanation; cards return before
  generation. Completed jobs are cached; expired running jobs never silently rebill.
  Frontend DeferredExplanation polls at most30 times and displays BELOW cards, preserving
  comparison/input usability and avoiding late conversation overwrites. New turns clear
  the pending explanation ID; job responses never change conversation version/state.
- `services/advisor.py`: short NOWAIT operation claim/commit before graph work; final
  publication checks version, nonce and unexpired90s lease. Request ID/digest remains
  idempotent; late/concurrent/uncertain operations cannot overwrite newer state.
- Agentic security: historical2026-12-02 changes/report in `docs/agentic-security.md`;
  published in the approved batch above. Explanation publication rechecks owner/kind/
  running state/lease/expiry under bounded locks; only pending jobs start, no implicit
  retry/rebilling. Credential-pattern/configured-secret egress guards run before LLM
  admission; normalized prose filtering supplements exact evidence validation and
  external authorization. These are limited defenses, not comprehensive DLP or proof
  against prompt injection. Existing27 agent regressions remain intact.
- Backend/browser hardening2026-12-05: `docs/http-security.md` records reproduced
  Host-derived Origin trust, missing early/error and nested Nginx headers, unbounded
  body waits/events and direct proxy-mode bypass. Shared configured-origin checks,
  exact configured-host/loopback allowlist, outer security headers,16KiB/10s/1024-event
  body bounds and authenticated proxy/client-IP helper now cover them. Admin peer
  throttles share trusted IP resolution; Uvicorn explicitly ignores forwarded headers.
  Production requires exact HTTPS origins/secure cookies/secrets and a non-owner,
  non-elevated DML-only DB identity (`repositories/runtime_security.py`). Read-only
  inspection found local development role is superuser; NOT changed. Compose requires
  RUNTIME_DATABASE_URL; migration identity is separate and unset before Uvicorn.
  Docker backend/frontend drop capabilities and forbid privilege escalation; actual
  Docker/Nginx unavailable, so real image startup/TLS/proxy/header behavior is pending.
  No DB schema/catalog/vector/prompt/gold changes in this security task. Scoped npm
  lock update cross-spawn7.0.6→7.1.2 fixes known Windows development-tool advisories;
  fresh npm audit0, OSV query71 Python pins/71 results/no errors/no known advisories.
  Optional embedding/native/image/system dependencies excluded from that audit.
  First HTTP reproductions16fail/1pass; final32 dedicated HTTP/config tests. Fresh full
  backend617pass/57.30s, frontend42pass;4 desktop/mobile browser checks pass/3.2s.
  Architecture/secrets/Ruff/mypy111/ESLint/TypeScript/build/diff pass; existing3D chunk
  warning remains. Free contract `abe1c2f1-465c-4c75-9eff-cc06f39e5721`:116/116,
  gatepass,0 provider calls/cost; no new paid/live attack-resistance claim. Local logs
  `.local/security-*`; main backend restarted PID25418 with authorized eval worker
  preserved, health/ready/catalog200, unauthenticated admin401, forged Host400;
  frontend5173/brands200 with DENY. Isolated8001/5174 test processes stopped. Prior
  commerce work and empty staging preserved; this task has no commit/push permission.
  Next: provision restricted deployment role, actual nginx/container/TLS/firewall/real-IP
  tests, backup/restore and abuse/capacity tests before public release; not certified.
- `ai_runtime.py`: actual HTTP provider attempts reserve atomic PostgreSQL budgets:
  12/min/peer,100/day/peer,2000/day/global;2 provider slots/worker. Cache hits free.
  Shared production AI_HASH_SECRET (>=32 chars) HMACs peer addresses. Separate URL-safe
  AI_PROXY_SECRET authenticates nginx-only X-Real-IP; spoofed/untrusted headers ignored.
  Compose/env example/nginx template updated; actual Docker/nginx binaries unavailable,
  so image/template startup is NOT locally verified. Startup validates production hash
  secret. Privacy-safe JSON AI logs and protected `/api/admin/analytics/ai` aggregate
  purposes/model/status/p50/p95/actual tokens without prompts/IDs/cookies/addresses.
- `ai_maintenance.py`: scheduled300s cleanup of expired sessions/jobs/budgets/30-day
  metrics in bounded100-row batches with advisory lock/SKIP LOCKED. Optional photo
  refresh1–50/run (AI_IMAGE_REFRESH_BATCH defaults0) uses existing bounded canonical CDN
  downloader/cache; observed SHA excludes obsolete images/similar anchors even at the
  same URL. Failed images back off1h without inventing a hash or starving the queue.
  Actual1-photo refresh succeeded; one observed version, no prior version change.
  Other images are NOT claimed freshly byte-verified. Regeneration stays offline via
  existing CLIP worker --apply --refresh-images, never HTTP inference.

Evaluation and actual verification (no invented accuracy/SLAs):

- Initial audit suite10/10 failed before fixes; phase1 full233 and51 focused incl actual
  failed SQL passed. Later full236, then251 passed. Final **254 passed** (3 existing Alembic warnings), using
 `/private/tmp/rad-ai-final-20261129 --capture=sys`. Earlier two final attempts had
 ENOSPC fixture setup errors despite251 prior passes; only task-owned temporary files/
 preparation cache were removed. The complete final rerun passed after cleanup.
- `scripts/benchmark_retrieval.py --expanded`:112 actual-catalog synthetic cases,
  20 development/20 held-out model families, partial/typo names and bilingual measured
  proxies/unjudged descriptions,0 hard violations. E5 held-out MRR.93 vs gated CLIP.7937;
  proxy NDCG.4776 vs.3984. Full public cases/results `docs/retrieval-benchmark-expanded.json`.
  NOT human relevance/fit labels. Original benchmark FP32/earlier recipe, not deployed
  FP16/provenance-recipe accuracy. No ANN needed for1167 products.
- Actual deployed recipe probe `scripts/probe_text_retrieval.py`: five queries ×9 cards,
 0 hard violations/degradation,1167 fresh E5/2334 unchanged CLIP vectors; max passage260
 tokens,0 truncations. Cold technical4.195s, warm broad1.053s, restricted63.5ms;
 name3.17s including CLIP load; visual1.784s. `docs/text-retrieval-smoke.json`. Incremental
 rerun wrote0/skipped1167, no encoder loaded. Original/local tokenizer parity6 cases passed.
- `scripts/evaluate_ai.py --live`: actual Metis8 calls,7 semantic checks passed incl
 size42, inclusive bounds, soft needs, constraint preservation and first/third refs.
 `docs/ai-live-evaluation.json` records actual timings/tokens. Earlier5-call attempt
 aborted before retrieval because007 was not applied; not counted successful. A false-
 omission harness assertion was corrected against the defined representation, no new
 call. No token price or human accuracy inferred.
- `scripts/smoke_ai_http.py --live`: real HTTP2 provider calls,9 strictly eligible Nike
 under250g cards with E5, separately LLM-validated explanation, repeated job cached.
 Cold cards10.115s/explanation10.431s separately; `docs/ai-http-smoke.json`. Actual AI
 metrics recorded both attempts with tokens. These observations are NOT latency SLAs.
- `tests/test_ai_delivery.py`:100 atomic quota attempts;100 ASGI requests/8 in flight
 on independent fixture DB sessions (1 advisor200/19 conflicts,80 manual200), no paid
 calls; `docs/ai-load-evaluation.json`. Not a production capacity test. Current desktop/
 mobile deferred browser2 passed; category/manual/error/draft regression6 passed.
 Front32 Vitest, build, TypeScript, ESLint passed; Ruff/mypy78 and pip check passed.
 Final Ruff/mypy78, compileall and source whitespace/dependency checks passed.
 Final frontend build passed (2.38s; existing chunk warning). After the final backend
 restart, /api/health, /api/ready and http://127.0.0.1:5173/finder each returned200.
 Backend/frontend serve loopback8000/5173; process state is transient. Final source is
 ready; no pending code/test
 delivery steps, no commit/push.

Models/data, caches and private backups remain ignored. Catalog/commerce values are
not invented or reimported. Remaining external measurements: human-held-out relevance,
visual/fit evaluation, actual Docker/public deployment and production-scale/provider
load. Operator must set deployment secrets/model assets and opt into scheduled image
refresh. No claim that these external checks have been performed.

## LLMOps evaluation panel v6 and language reliability (2026-12-02)

Current default v6.1: `content/evals/shoe-v6.1.json`,227 cases (116 free,111 live;
full maximum120 calls). Previous v6 file/snapshots remain unchanged. After the user's
new daily-style screenshot, a separately authorized5-call diagnostic budget reproduced
provider-success/validator-failure on usage=all-day wear with literal "روزانه بپوشم".
`intent_evidence.DAILY_WEAR` recognizes contextual daily-clothing use (not mere daily
running frequency or negative use); preference evidence checks normalize via literal()
for Arabic/Persian characters/ZWNJ. Hiking usage accepts literalکوه. Strict source,
numeric, polarity and medical guards remain. Subjective style stays semantic text,
not an invented measurement or fashion guarantee. Prompt/ranking/schema/DB/vectors unchanged.

`IntentNeedsClarification` distinguishes domain validation rejection from provider
unavailability in advisor_intent; advisor API422 asks for editing and preserves prior
requirements/version; real provider failure stays503. The subclass still extends
IntentUnavailable for other existing consumers. Finder preserves draft and suppresses
same-ID retry for422; explicit edited submission creates a fresh ID. No automatic
provider retry. Core extraction rejection still FAILS eval;422 is not counted as success.
Added18 red/green language/HTTP regressions incl preserving nonempty existing weight
constraint;10 failed before fix. New v6.1 adds1 live everyday-style scenario and8
positive/negative guards, all explicit gold/regression (no history overwrite).

Fresh375 backend passed/51.36s;116/116 free contracts,100/gatepass/0calls;32 frontend unit,
types/ESLint/build pass (old chunk warning);2 synthetic desktop/mobile advisor-error
journeys passed/3.3s, retaining draft/no auto retry/new requestID.101 focused passed
before final2 negative controls,18 final controls pass. Ruff/mypy96/architecture/secrets/
diff checks pass. Source-matched measured report `docs/advisor-daily-validation-2026-12-02.json`.
Budget5/5 spent:1 pre-fix failure,3 post-fix direct successes, real HTTP original request
200/clarifying with all-day wear and no unsupported/hard fields.16818 input/679output,
estimatedUSD0.000938608 from frozenNov29 tariff (1 uncached assumption, no wallet proof).
Private receipts `.local/advisor-daily-20261202/`, free eval `.local/evals/daily-20261202/`.
No complete paid v6.1 run or claim that all6 old failures/soft-brand semantics are fixed.
Previous120-call v6 budget is separate, fully spent; no further paid calls authorized.
Implementation-stage local changes were preserved and later published under the
explicit2026-12-02 batch approval listed in the repository checkpoint.


Frozen v6 baseline `content/evals/shoe-v6.json`:218 cases,108 free contract/110 live,
full maximum119 provider admissions;24 new intent,2 conversation and32 paired positive/
negative guard controls. Covers inverse wording, colloquial/Arabic/Persian/ZWNJ forms,
optional vs mandatory brands, numeric ranges/units/boundaries, unverified purchase size,
unsupported demands and preserved multi-turn constraints. Explicit gold/rubrics written
before inference; no labels generated from candidate output or LLM judge. v5 file and
historical snapshots preserved. Previously consumed negative-brand and budget families
promoted OUT of historical holdout before adding close regression paraphrases. Remaining
legacy holdout has prior exposure, not a genuinely untouched generalization set.

`rad-evaluator-v4` / `task-family-exact-v3`: equal family weight WITHIN equally weighted
stages, exact rational thresholds. Any target error rejects the gate, as do critical
failure, incomplete coverage or any family/overall score below90. Old scores remain
historical, incompatible as formal baselines. Added5 evaluator meta-tests: reproduce
old false-green target error and easy-paraphrase dilution before policy fix; detect
optional-brand hardening/dropped semantic meaning, contrast-control coverage/call caps,
and all-trial success. `evaluations/schema.py`, shared SCORE_VERSION in dataset/service/
grading prevent mismatched policy metadata. No schema migration/dependency/embedding/
ranking/prompt changes; preserve earlier uncommitted inverse-weight validator repair.

Admin UI shows target-error count/reasons and family scores, preserves failed full-run
verdict while viewing a focused run, and certifies full-version test presence only for
all-target/all-profile, matching suite/code/model, all selected live cases and no case-ID
subset. Both 'tested' and 'passed' are distinct; a completed failing full run warns.
Historical reports retain old-policy text. Existing RTL/Glass/Latin-digit design kept;
ui-ux-pro-max guidance applied. Docs: `eval-language-coverage.md`, updated eval guide/index,
measured `eval-language-validation-2026-12-02.json` (paths under docs/).

Fresh checks:357 backend passed/46.64s;32 frontend unit, types/ESLint/build pass (existing
3D chunk warning),8 desktop/mobile mocked-admin browser tests passed/11.6s. A UI test
selector matched2 status elements and a number expectation ignored the existing1-decimal
formatter; fixed the tests without weakening semantic criteria. Mobile synthetic panel
screenshot inspected. Ruff/mypy96/architecture/secrets/doc links/diff checks passed.
Free v6 all-contract108/108,100/gatepass,0calls, current-source receipt at ignored
`.local/evals/language-20261202/contract.json`.

User explicitly authorized120 actual calls, all consumed, no additional paid budget.
Full Live5d4a0ca0-8062-41b2-b346-41851bd9faad:104/110 pass,6 errors,99.14 family/task
macro, simple case success94.55%,gateFAIL,coverage1,112calls,wall316012.69ms,p50/p95
2492.99/6665.45ms. Current app hash4fde1afd2f08e9dc122f03c12d64cff940d28d0d35c45aa9fd79e27e03630295;
evaluator c95df9fb49e8d6b71b98d08d345a33cb9d77cbd9ac42eb639c20a950e43298ae.
No compatible protocol baseline; this establishes a failing v6 baseline, not approval.
Errors: intent_hiking_size,intent_soft_daily_1,v6_hiking_size,v6_inverse_3,
v6_orthography_2,v6_walk_orthography (IntentUnavailable→ValueError; exact rejected payload/
rule not retained; do not invent root cause). Focused5f0b6a78:two cases×3,3 pass/3errors,
score50/fail; inverse_3 failed3/3, orthography_2 passed3/3 but original error remains.
Focused28557d47:soft_brand_0×2,1 pass/1 semantic fail,case score0/fail: 'preferably adidas'
became mandatory brand. Candidate oracle caught this silent error (hard_exact).
Total120calls,400866 input/18455output tokens,0 unknown usage, summed wall340642.73ms,
estimatedUSD0.022134541 using frozenNov29 public tariff, not confirmed wallet debit.
No automated paid retries. Receipts/controller ignored locally; summaries public report.

This task fixes eval coverage/policy/presentation, not every discovered production defect.
Next: controlled diagnostics plus free regression for the6 extraction/validation errors,
consistent soft-brand semantics, then NEW budgeted full/stability eval; preserve failure
gold/history. Human-reviewed relevance and genuinely fresh held-out families remain
unverified. Started with3 prior local files on83f0153; fresh fetch0/0, preserved them.
No current-task commit/push authorization; all current edits remain local, staging untouched.

### Historical v5.1 implementation and judge audit (2026-11-29 → 30)

Implemented locally at `/admin?section=evals`; guide `docs/llmops-evaluations.md`.
Automatic startup/CI are contract-only/free; live runs require explicit authenticated
admin initiation and a bounded call budget. Publication of this completed batch was
explicitly authorized2026-11-30; no standing authorization for future tasks. Fresh
fetch showed0/0 at b4dba65 before delivery; unrelated edits/staging preserved.

- Core paths under `backend/app`: `evaluations/{schema,contracts,dataset,oracles,
  targets,grading,runner,costs}.py`, API/service/repository/model `evaluations.py`,
  schema009; frontend `components/admin/`, `lib/evaluations.ts`. No new migration,
  dependency, catalog/vector data or credential changes in the judge audit.
- Current default `content/evals/shoe-v5.json`, version `rad-shoe-eval-v5.1`:
  160 synthetic/audit cases,136 regression/19 holdout/5 development,11 task types.
  Previous JSON versions and immutable run snapshots retained. Consumed failure
  families leave holdout, including distance-guarantee on2026-11-30. Labels still
  need human calibration; no population/relevance/fit accuracy claim. All judges
  deterministic; nondeterministic behavior is actual model inference, not LLM judging.
- Live84/max91 calls, regression60/max65, smoke8/max10. Free contract76 cases.
  Eight isolated model-generation tests and four real deterministic production
  RAG answer/comparison tests are distinct, despite sharing the grounding task.
  Production numeric Q&A does not use an LLM. `RunInput.case_ids` selects focused
  known cases only; panel labels focused results and never presents them as full.
- Rubrics declare exact typed expectations/criterion keys; evaluator-v3 with unchanged
  task-balanced-exact-v2 score = mean stage fully-passing case percentage (all criteria,
  all repetitions). Threshold90,critical-zero/full coverage; incomplete has no final
  score. Field F1 and identity MRR are secondary, not semantic relevance labels.
  Exact fields now use typed equivalence (250==250.0,True!=1), preserve zero and only
  normalize false exclusivity flags. Explicit alternatives may add source-grounded
  redundant activity usage but cannot drop required preferences or add unrelated ones.
- Frozen SQL gold independently checks full eligible population/counts and numeric
  reference completeness; missing context facts cannot silently redefine expected
  outputs. Grounded grading checks units/values/IDs/allowed wordings, uniqueness,
  mandatory/requested coverage, ranking, allowed follow-ups and public rendered
  answer/cards/reference IDs; a forged validated flag cannot pass. Every conversation
  turn has its own expected intent. Source/data/evaluator/prompt/dependency hashes
  prevent invalid baseline comparisons; code/model changes are allowed treatments.
- Deterministic production answers in `services/rag_generation.py` no longer truncate
  after8 facts. `services/rag_context.py` no longer drops facts after12 in large local
  comparisons:9 products/6 attributes bound cardinality, while recommendation LLM
  prompt limits remain. Numeric SQL oracle and large-context tests cover omissions.
- Worker uses short transactions, owner leases, cancellation, no automatic paid retries,
  separate eval quotas30/min200/day plus global cap. Quota waits excluded from target
  latency; target/grading/wall timing separate. Grader/instrumentation errors make
  coverage incomplete, target/provider errors remain failures. Runtime source hash
  rejects stale imports; restart/reload backend after Python changes.
- Separate human1–5 reviews never overwrite automatic gold/gates. Source/holdout
  calibration and subjective helpfulness remain future work; no LLM judge was added.
- `ai_runtime.py`/`llm.py` capture numeric cached/write/reasoning usage in eval
  observations only. `costs.py` freezes public Metis pricing from
  `content/evals/metis-pricing-2026-11-29.json`; rates rechecked unchanged2026-11-30:
  short input$.11/M,output$.55/M,cachedinput$.011/M, larger tier captured. Missing
  usage makes total cost unknown, not0; known subtotal separate. USD estimate is not
  wallet debit or invented toman FX. No prompts/credentials in reports or logs.

Historical real eval-driven fixes (2026-11-29): qualitative high shock absorption
maps to cushioning-high, not foam softness; stack/width limits are not drop; English
inverse weight/negative signs; explicit gym category; free pure-brand removal;
reference attributes come from user/pending topic. F1 numeric equivalence, optional
derived comparisons and exact redundant gym variants corrected. Original history
not rewritten. Full v3:76/84,92.63/gatefail,90 calls; focused v4:8/8,100,7 calls.
Combined97 calls,332974 input+15878 output,265.029s,estimatedUSD.0215636465. No full
final v4 paid rerun was claimed. Details `docs/evaluation-validation-2026-11-29.json`.

Fresh2026-11-30 verification/report: `docs/evaluation-validation-2026-11-30.json`.
- Full live `8ffd9a2a-a812-4853-8960-ea7241adc067`:81/84 pass,95.18/gatefail,
  89 calls,298560 known input/15135 known output tokens,346.847s wall,p50 target3.265s,
  p95 10.877s. Two reference false negatives (legitimate walking usage;42 km synonym)
  plus actual provider ReadTimeout on pipeline_empty. One usage record unknown;
  cost total unknown, known estimate subtotalUSD.0206393. Timeout remains failure.
- Corrected exact walking variants and distance abbreviation regex; consumed distance
  family moved to regression. Focused `5d8886d0-fd56-4904-abf6-aeb0989d675b`:three
  cases ×3 repetitions,9/9 pass,100/gatepass,9 calls,30240 input/1351 output,30.025s,
  p50 2.974s/p95 3.762s,estimateUSD.001078363. No automatic retries.
- Combined98/100 task admissions,328800 known input+16486 known output,376.872s,
  known cost estimate subtotalUSD.021717663 plus one unknown-usage timeout call.
  Full saved-output offline regrade against corrected references:83/84,95.83/fail;
  not fresh inference, official baseline or rewritten DB history. Focused100 is not
  whole-suite100. No complete paid final-v5.1 run; large-context-only correction
  occurred after paid runs and was checked free, not claimed live-verified.
- Four initial red tests reproduced bugs;24 new judge tests include valid controls,
  15 corrupt-output cases and nine-product large-context boundary. Final
  `.venv/bin/pytest -q --basetemp=/private/tmp/rad-eval-boundary-final-1130 --capture=sys`:
  **318 passed**,3 existing Alembic path_separator warnings. Ruff backend/scripts
  pass; mypy92 modules pass; `git diff --check` pass. Frontend unchanged, not rerun this task; previous
  32 unit/4 eval-browser/build checks are historical2026-11-29 only.
- Latest source-matching free contract run `95981337-a66e-4ad1-bb2f-0bca7d95e290`:
  76/76,100/gatepass,zero API calls. DB remains head009. Backend8000 autoreload/
  Vite5173 runtime status transient. Staging was empty at audit finish. Detailed private
  receipts/controllers in `.local/evals/validation-20261130/`; no credentials printed.

No pending implementation checks. A future paid full-v5.1 run can establish a fresh
formal baseline; human relevance labels and broader stability/load tests remain
separate work. Do not erase timeout history or infer universal accuracy from this set.

## Harness engineering — completed local delivery (2026-12-01)

Comprehensive user-requested runtime/evaluation/development audit and justified
implementation. Full Persian report with28-capability initial/final table, defects,
6 actual Mermaid diagrams, changed files and production assessment:
`docs/harness-engineering.md`; machine report `docs/harness-validation-2026-12-01.json`.
New focused onboarding `docs/index.md`, workflow/DoD `docs/development-harness.md`,
AGENTS rules and portable README commands. The audit initially finished before Git
publication; the subsequent checklist request authorizes local commits only. No push,
deployment or new paid inference was performed.
No dependencies, migrations, catalog/vector edits, ranking-weight or UI changes.

- Before fixes:318 backend tests passed/3 Alembic warnings/40.35s. Six red tests
  reproduced field-local removal leakage, ignored pre-results weight removal,
  needless numeric router calls, duplicate snapshot IDs, future state downgrade and
  full system/schema budget bypass. Two hostile/medical-source examples also red;
  missing offline-worker queue filter independently reproduced without billing.
- `services/requirement_changes.py` validates each clear operation against its own
  clause; explicit weight/brand/drop removal works before/after results. Pure factual
  ordinal questions use deterministic routing. Ambiguous compound language remains
  conservative/clarified, not silent relaxation. State rejects duplicate identities
  and unsupported future versions; pending follow-up preserves its original question.
- `services/llm.py`: complete rendered text/system/schema budget before client creation
  or admission; UTF-8 token upper bound64000 with128 reserve is conservative visible
  text accounting, not exact billed usage/provider wrapper proof. Configurable output
  cap4000,timeout15s,per-operation4 calls,per-process2 concurrency. No automatic paid
  retries. Provider remains Metis/gpt-6-luna with LangChain; SQL/ranking stay independent.
- `core/observability.py`: own request ID, bounded128 content-free JSON events/request,
  stages including nodes/intent/SQL/evidence/encoding/ranking/generation/validation/
  total session. No raw text/cookies/addresses/secrets. Encoder cache hits may bypass
  inner miss-only timing. `core/ai_errors.py` stable evidence categories. The original
  Dec1 scope had no persistent trace table; the Dec4 implementation below supersedes
  that limitation. Existing aggregate AI metrics retained.
- `core/testing.py` refuses production mode and unsafe DB targets before engine/schema
  creation. Local tests still use disposable random schemas; separate low-privilege
  credentials are necessary for tunnels/mislabeled DBs. Pytest blocks real model
  construction unless explicitly replaced by fake. `make test` no longer invokes
  browsers. Browser config and per-test guards keep3 @live cases opt-in/loopback.
- Contract CLI now claims only its own ID AND contract mode, preventing a race into
  another queued admin live run. Default background worker still executes authorized
  admin work. Eval provenance records effective output/options/limits and runner/costs
  fingerprints. Dataset/gold unchanged:160 total,76 free contracts. New regression
  cases are20 software tests, not fabricated model-quality labels.
- Production config validates secure cookies, hash secret and explicit origins.
  Compose keeps production default/secure cookies; HTTP previews need explicit dev
  settings. `/ready` returns safe503 on DB failure; `scripts/doctor.py` has no paid
  calls/downloads/data import and optional read-only DB diagnostics. Historical local DB head009,
  vector0.8.7,1167 products; CLIP/E5 assets present, not proof of operational inference.
- Make targets for doctor/health/architecture/secrets/unit/browser/offline eval; AST
  checker enforces provider/layer boundaries with5 named historical presentation
  adapter exceptions. Secret scanner handles provider/private-key patterns and private
  paths without echoing values; it is not complete DLP. `.codex/config.toml` is the
  intentional tracked repository config exception, still content-scanned.
- CI adds read-only permissions, blank provider key, isolated DB, pip check, architecture/
  secret gates and frontend-only mocked admin browser checks. New CI not pushed/run
  remotely; no branch protection or real Docker/TLS/restore verification claimed.

Fresh final checks (all actual, no live API): full pytest338 pass/0 warnings/40.60s,
including100-request/8-slot ASGI isolated mocked load: advisor1 success/19 expected409,
manual80 success; advisor p50/p95=12.04/34.55ms, manual60.3/143.17ms. Public report
`docs/harness-load-2026-12-01.json`; not provider or production capacity latency.
An intermediate full run334 pass/3 fail exposed incomplete test Settings fake and
source-error-message compatibility; corrected, targeted55 and final338 passed.
Ruff pass,mypy96 pass,pip check pass (not CVE audit); frontend ESLint/TypeScript/build
pass (existing large3D chunk warning),32 unit pass. Browser default discovery87,
16 selected desktop/mobile pass;4 same eval cases rerun with unreachable backend
also pass. Remaining71 default combinations and9 opt-in live instances not executed.
Selecting a live test without opt-in ran none; no paid or hidden retry was made.
`make architecture secrets doctor`, `make health`, new doc links and diff check pass.
Read-only real-catalog cross-check also matched6 SQL weight/drop facts for EVO SL,
Pegasus41 and P-6000 against current RAG context; injected stale999g explanations
required unverified-snapshot limitations and were not accepted as current weight.
This is engineer-verified source truth, not human relevance/comfort labels.

Current-source free eval `5f03147d-03ed-46aa-92bc-f83128ebb447`:76/76,100/gatepass,
0 calls/tokens/API cost,10.633s wall,p50/p95 target3.38/500.87ms. Formal comparison
with first current-protocol run a6ffaf6e:100→100, no case regression; p95 delta+17.62ms
is an observation, not an SLA or controlled speed claim. Pre-task evaluator protocol
is not comparable. A duplicate CLI creation was correctly refused while this automatic
free run was active; that same completed source-matching run was followed/saved. Latest live evidence remains Nov30 report
above, not new model quality. No new human calibration, CVE audit, production p99/RSS/
pool utilization or wallet-cost guarantee. Private raw receipts/JUnit/doctor under
`.local/harness-20261201/`; temporary frontend5180 stopped, user5173 service preserved.

No pending local implementation checks. Local MVP ready within tested scope; public
production **not ready** until fresh budgeted Live/human relevance/security/dependency
review, actual HTTPS/proxy/cookie deployment, Docker, backup restore and production
capacity/budget checks. Medium next work: persistent stage observability/monetary
ceilings if required, retire5 old adapters, broader language/legacy-snapshot coverage.
Do not claim universal correctness, human accuracy or production SLAs from this suite.

## Authorized publication / CI / actual-model validation (2026-12-01)

User authorized normal push, CI fixes and a bounded actual-model evaluation; no
public deployment.09af43f harness was pushed;419e21d fixed Playwright installer/config
cache mismatch and CI46557368776 passed. Later docs-only91c3763 pytest failed; diagnostic
218547e added JUnit artifacts/public failure annotations (no retry/skip), and run46559496541
identified the advisor load-test failure. Controlled reproduction confirmed the actual
finalization lock race;6f9b6d6 fixes it. BOTH jobs in exact-commit CI46560507024 completed
successfully. All commits preserve established author/co-author metadata. Public raw
logs required sign-in/admin access; no credentials printed/persisted, no permissions
changed. Branch protected=false observed; branch protection remains partial/unmodified.
Local/remote delivery uses normal pushes/fresh fetch; verify current sync on each task.

Full protected-admin Live run115ff3ed-fc44-42a0-a77f-8a868548a729 on clean419e21d,
source52f7b2d3… (same app/evaluator/prompt/corpus as final harness audit):84 cases,
83 pass/1 error, macro score99.67, gate pass, coverage1,0 critical failures,84 calls.
Wall361934.09ms, target p50/p953694.18/9492.58ms. The error is intent_hiking_size
(`برای کوه سایز ۴۲ میخوام`): provider statusOK, domain ValueError wrapped in
IntentUnavailable. Exact rejected payload/rule not retained; do not invent root cause.
Explicit focused runb4dc63d8-f679-439f-bc4d-9b3763c9ba47:3 trials,2 pass/1 same error,
subset exact-case score0/gate fail because all repeats must pass. Preserve original
failure; defect remains open, no runtime/prompt/gold/guard modified to make it green.
No compatible full live baseline: no formal improvement claim; this run establishes
one. Human calibration remains unverified, numeric fields F1 excludes target errors.

Task total87 actual admissions of announced100 cap,289931 input/13872 output tokens,
0 unknown usage,379707.95ms summed run wall. EstimatedUSD0.020343037 from frozen public
Metis tariff, freshly confirmed unchanged; actual wallet debit unverified. No automatic
paid retries or LLM-judge calls. Private controller/receipts at ignored
`.local/evals/publication-20261201/`; results accessible through authenticated admin.
No dependencies/migrations/catalog/vector changes. Application change after the Live run
is solely the session finalization locking repair below; no LLM prompt/evaluator/model/
retrieval/ranking changes. Full Live83/84 is PRE-repair hash52f7b2d3, never relabel it
as a new full paid run for the current hash.

`docs/publication-validation-2026-12-01.json` records actual CI/model/cost evidence.
Historical audit remains unchanged. `docs/harness-checklist.md` now35 verified/9 partial/
1 unverified: D07 real CI and E08 live eval capability verified; E08 does not mean all
model answers pass. D08 branch protection partial; O06 public production still unverified.
Index/eval guide link latest evidence. Fresh `make architecture secrets`, `git diff --check`,
report totals/CI/source-hash assertions and local documentation link checks passed.
Diagnostic run46559496541 on218547e exposed the exact HTTP load test failure:
0 successful advisor turns instead of1. Root cause deterministically reproduced: graph
completion under a competing short row lock makes NOWAIT finalization fail409 too.
Fix `repositories/advisor.find(wait=True)` only at finalization; initial admission still
NOWAIT. PostgreSQL transaction-local lock_timeout=2s bounds the wait, while current
owner/version/lease and idempotency checks remain. No model retry or longer LLM transaction.
Added controlled lock-holder test: failed409 before fix; after fix short lock200 and
long lock409 within DB timeout; duplicate IDs never re-run graph.28 targeted passed/7.03s,
complete339 passed/42.41s before final parametrization, then2 final variants passed/2.74s.
Ruff/mypy96/architecture/secrets/diff checks passed. Fresh free contractb7348953-f9d5-47a8-
a148-52e988da9ab9:76/76,100/gatepass,0calls, currenthash19c2810121316aa3cbfd15b77f7d66eda35f3217f5033595d5e4c3ff3b0080dd.
Repair6f9b6d6 plus memory/report pushed normally; actual remote CI46560507024 passed
both jobs with the final parameter variants enabled (340 backend tests collected).
Final evidence-only docs update preserves this verified runtime source checkpoint;
no remaining implementation checks or further paid runs are authorized automatically.
Next repair should reproduce hiking/size rejection
with controlled output capture, preserve safety/expected size semantics and measure a
new explicitly budgeted full run; do not relabel focused results as full-suite accuracy.
Other next work: human relevance labels,5 historical adapter exceptions, observability,
production security/TLS/proxy/Docker/backup restore/real capacity and billing ceilings.
