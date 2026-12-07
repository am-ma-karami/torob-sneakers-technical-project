# RAD homepage studio refresh — 2026-12-07

## Accepted canonical version

After reviewing the implementation, the user accepted this design as the main site
version on December7 and explicitly authorized publication. Commit
`0659be1ace6619c1145d9d871c5451ed73f3aa99` was fast-forwarded into the repository's
verified default branch `feat/volumetric-shoe-intro`, preserving the existing two-person
attribution. A normal atomic push published the default/design branches at0659be1
and the backup branch at92b1e6a; fresh fetch verified all3 full SHA pairs and a clean
working tree. Subsequent documentation-only closure records this acceptance.
Continue future work from the canonical default branch. The initial local-only
publication limit below applied during implementation and was superseded by this
specific approval. No production hosting deployment or remote CI pass is claimed.

## Subsequent featured selection

A later user request removes Nike Pegasus41 from the curated homepage list. The local
selection is now EVO SL, Novablast6 and Endorphin Speed5; all original assets and the
Pegasus catalog entry remain. The comparison preview follows the first2 featured
items. Implementation-stage4-model verification below describes0659be1, not this
subsequent change; fresh selector checks are recorded in MEMORY.

## Recovery checkpoint

Before editing, Git status/index were clean, with no new relevant untracked files.
A fresh fetch confirmed the baseline branch and origin identical at
`92b1e6a5c530b8b4fec5506cbe0be4f091f63d4d`, including the latest anatomy-card removal.
This was an exact current-tree checkpoint, not an assumption that HEAD included
uncommitted work. All610 tracked source/config/asset files were byte-checked against
an independent Git archive. Existing local credentials, raw data, node_modules,
build outputs and caches were excluded. All frontend public studio models/photos
and brand assets were already tracked; none needed recovery from ignored files.

- Backup branch: `backup/home-before-redesign-20261207-115503`.
- Backup commit: `92b1e6a5c530b8b4fec5506cbe0be4f091f63d4d`.
- Design branch: `design/home-refresh-20261207-115503`.
- Supplemental local archive: `/private/tmp/rad-home-before-redesign-20261207-115503.tar`.
- Archive SHA256: `7a43f30df84fc013d805ada551f92603aca0417befeb10d9266e9e2a87cbb4d4`.
- Private screenshots/checkpoint manifest: `.local/home-refresh-20261207-115503/`.

The persistent recovery reference is the backup branch, now also on GitHub; the OS may eventually
clean its temporary directory. No reset, clean, history rewrite, force push or source
asset replacement was used. The existing private data/configuration were not changed.
Implementation was originally authorized for local commits only; its later approved
publication is recorded above. The original source checkpoint remains unchanged.

With a clean working tree, safely view the original implementation:

```sh
git status --short
# Continue only if there are no unsaved changes; preserve any new work first.
git switch backup/home-before-redesign-20261207-115503
git rev-parse HEAD
# Must be92b1e6a5c530b8b4fec5506cbe0be4f091f63d4d.
```

The design snapshot remains on its own branch. Return to the accepted current version using:

```sh
git switch feat/volumetric-shoe-intro
git log -1 --oneline
```

The running Vite server reloads the checked-out source. After a reboot, use the
existing setup commands; no import, migration or re-embedding is needed. This is a
source/design checkpoint; live external inventory/FX observations are dated data,
not frozen by checking out a UI branch. Do not copy the temporary archive over a
working checkout or blindly restore unrelated database/private configuration.

## Design and implementation

The landing page introduces the product beside the shoe in its first view: Persian
copy/actions on the right, one photographic3D model on the left. On mobile, copy
and actions precede the shoe. The signature is a softly lit, unframed shoe with a
small evidence panel, rather than a full-screen carousel that gates the product.

| Role | Token / implementation |
| --- | --- |
| Background | `--paper: #111315` |
| Surface | `--surface: #1B2024` |
| Main text | `--ink: #F3F4EF` |
| Secondary text | `--muted: #A7AFB4` |
| Accent / focus | `--accent`, `--cool: #B8E3CF` |
| Primary-button ink | `#111315` |
| Glass edge | white12%;18px blur with solid fallback |
| Type | Existing local Vazirmatn for Persian, Manrope for model names, isolated LTR values; no new fonts/dependencies |

`glass.css` updates shared palette, header and primary buttons. Scoped
`pages/home-studio.css` controls landing composition, spacing, restrained lighting,
comparison and mobile behavior. The header, model-info panel and rotation controls
have translucent surfaces, fine borders and edge highlights; ordinary sections use
opaque surfaces. Fallback glass is solid when backdrop-filter is unsupported.

`Home.tsx` preserves the old query-string catalog redirect and uses existing
`/featured` and `/taxonomy` queries. No hardcoded total remains on the homepage.
Quick-start links use confirmed taxonomy IDs `running-shoes`, `walking-shoes`,
`sneakers`, `training-shoes` and the existing `/shoes?category=...` contract.
Model/brand search submits `/shoes?q=...`, using the actual catalog logic.

The full-width finder teaser is replaced by a two-part introduction and an explicitly
noninteractive sample of real finder criteria (activity, forefoot space, weight,
foam). Both CTAs use the existing `/finder`; no fake selectable preview or new
preference-transfer contract is introduced. The removed anatomy-promotion section
stays absent. Detail-page anatomy/layer behavior remains intact.

`FeaturedShowcase.tsx` reuses all4 original GLBs/color mappings and photographs:

- Only the selected model loads; next models load on selection, not all on arrival.
- Pointer drag and named keyboard-accessible rotation buttons control the angle.
  Tiny pointer tilt is disabled during drag. There is no idle rotation/inertia.
- Passive native scroll adds at most0.035 turns (12.6degrees) and never prevents wheel
  events, locks touch scrolling or requires passing all models. Touch uses pan-y.
- Explicit model selectors/previous/next change metadata, exact mapped-color detail
  link, poster and keyed3D stage together. The old model is not relabeled while the
  next asset loads. The existing renderer remains dynamically imported.
- Reduced-motion/save-data/disabled3D and failed model loads use a stable photographic
  poster. All model selectors remain available. Reserved stage/control height
  prevents delayed product data from moving the next section.
- `OrbitStage.tsx` passes bounded optional tilt to `orbit.ts`; geometry, texture
  recipes, product identities and existing model assets are unchanged.

`HomeComparison.tsx` is an intersection-triggered lazy chunk. It selects the first2
real featured products and reads detailed metrics from the existing `/compare` API.
Images are matching existing local product photos. Three rows show weight, drop
and heel stack; missing measurements say «ثبت نشده». Differences indicate recorded
values, not a better shoe; differing test conditions are visibly labeled and the
full comparison exposes source/method/size. `comparisonUrl` supplies the exact
existing `/compare?ids=...` contract. No score, winner or measurement is generated.

Backend source, database schema, canonical data, vector stores, search/recommendation
logic, provider adapters and HTTP contracts were not modified. No paid calls made.

## Verification

| Check | Actual result |
| --- | --- |
| `npm run lint`, `npm run build` in frontend | Passed ESLint, TypeScript and Vite production build |
| `npm test` in frontend |48/48 unit tests passed (17 files) |
| Scoped isolated Playwright `intro.spec.ts redesign.spec.ts` |27/27 in38.7s across desktop1440, tablet820 and mobile390 |
| Real main UI |1440×1000,375×812 and844×390: actual3D and2 comparison photos loaded; home/catalog/detail HTTP200; no horizontal overflow/JS errors/API POSTs |
| Failure and accessibility paths |4 exact model identities/metadata/detail links; pointer drag/idle angle/keyboard rotation; native wheel/touch scroll; reduced-motion photo selection; aborted GLB fallback; delayed data layout; all6 missing metric cells correctly unknown |
| Boundaries |Architecture/secrets/whitespace checks passed; no backend/data/vector/provider/dependency changes |
| Cleanup |Exact temporary8001/5174 servers and task-owned random schema removed; main8000/5173 retained |

Initial inspection found decorative-light overflow and missing comparison-image sizing;
these were corrected and checked in the actual browser. The original24 scoped tests
passed, then the added late-data case found a5px mobile shift (26/27). Reserving the
whole control area fixed it without relaxing the2px assertion; the entire27-test
scope was rerun successfully. The retired scroll-lock/4-static-article expectations
were replaced by the explicitly requested free-scroll/single-selected-model contracts.
No shoe/eval gold or backend tests were weakened.

Private receipts/screenshots stay under the ignored checkpoint directory. No claim is
made of production deployment, Safari/WebKit certification, whole-project live-model
quality or a new full backend regression run for this frontend-only change. The
existing approximately626k Three.js build chunk warning remains; renderer and lower
comparison content are lazy-loaded. Paid model calls:0. These are implementation-stage
results; the later user-approved Git publication changed no runtime code or data.
