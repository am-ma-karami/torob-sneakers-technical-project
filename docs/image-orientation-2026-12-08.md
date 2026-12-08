# Reviewed shoe-photo orientation — December 8, 2026

The presentation target is **toe pointing left**, selected from the main catalog:
**724 left / 443 right among 1167 product cards**. Each model contributes one main
card photo; variant-rich models do not receive extra votes for the target direction.

## Evidence and scope

Read-only PostgreSQL extraction selected exact current card/colorway URLs. Existing
primary-image cache was reused where applicable; other known public CDN photos were
fetched into a private audit cache with eight bounded connections, 20-second request
timeouts, an 8MiB response cap, no redirects and no environment proxy. One colorway
photo initially failed; its single retry succeeded. No paid inference was used.

A local foreground-outline heuristic proposed directions. Contact sheets of all
main-card photos and remaining colorway photos were then visually reviewed, with
larger checks for ambiguous white shoes. Forty on-foot main photos and one white
Veja required correction before producing the final catalog metadata. The heuristic
is an audit aid, not a runtime model or a claimed general-purpose accuracy metric.

| Reviewed population | Left | Right | No horizontal direction | Total |
| --- | ---: | ---: | ---: | ---: |
| Main catalog photos | 724 | 443 | 0 | 1167 |
| Colorway URLs | 1610 | 2235 | 0 | 3845 |
| Unique remote URLs, after overlap | 1994 | 2235 | 0 | 4229 |
| Existing studio/cutout local assets | 8 | 13 | 8 | 29 |

**2248 exact sources** require mirroring: 2235 remote and 13 local. The reviewed
scope totals **4258 distinct sources**. Do not add these table populations together:
the main-card and colorway sets overlap. Heel/vertical top/outsole views with no
horizontal heading remain natural. Lab charts and technical gallery closeups are
not assigned a guessed shoe direction.

Private receipts/contact sheets/downloads/source URL indexes remain under
`.local/image-direction-20261208/`, excluded from Git. The public JSON contains only
presentation fingerprints and aggregate provenance, not raw catalog data/photos.

## Implementation

- `frontend/src/lib/imageOrientation.json`: reviewed target and FNV-1a64 UTF-8
  fingerprints of exact source strings requiring a flip. All 4258 reviewed source
  fingerprints were checked for collisions; none occurred.
- `imageOrientation.ts`: exact reviewed-source lookup. Unknown URLs, changed URL
  versions, missing photos and matching model-name substrings do not imply a flip.
  This is presentation metadata, not an authorization or product-identity mechanism.
- `Shared.tsx`: `ProductImage` annotates the image pixels only. Catalog, picker/tray,
  comparison, color options, gallery thumbnails and fullscreen share the policy.
  The original `src`, names, selected-color URL and missing-image fallback remain.
- `FeaturedShowcase.tsx`, `shoe-studio/OrbitStage.tsx`: same annotation for the hero
  poster, model thumbnails and canvas. Mirrored 3D views reverse the pose input's yaw
  and horizontal tilt so existing drag/rotation controls keep their logical meaning.
  Interactive rotation can naturally expose other viewpoints; its initial/default
  facing is normalized. Reduced motion and renderer failure use the same facing.
- `ui-polish.css`: individual CSS `scale: -1 1` applies only to annotated image/canvas
  elements. It composes with existing hover transforms without reversing captions,
  controls, measurement labels, brand-logo components, charts or SVG anatomy.
- `vite.config.ts`: fingerprints have a separate static ESM chunk, loaded before the
  app renders. Main application JS stays479.89kB; metadata is42.77kB/21.74kB gzip.
  The existing626.41kB orbit chunk warning remains. No dependencies were added.

Original image bytes/URLs, database fields, source caches, embeddings, retrieval,
ranking and product measurements were not replaced or re-embedded. Ordinary pixel
mirroring also mirrors markings printed inside the photographed shoe; the actual
source remains available unchanged. UI labels and technical diagrams are preserved.

For a new or changed photo, inspect the exact source before adding its fingerprint.
Do not flip an entire brand/model: different views and colorways can face oppositely.
Unreviewed sources remain natural. A source changing bytes at an unchanged URL needs
renewed review; this static UI policy does not monitor remote byte changes.

## Fresh verification

- Frontend lint, TypeScript/production build and **51/51 tests in18 files** passed.
- Relevant non-live browser suite: **66/66 passed in2.5 minutes**, desktop/tablet/mobile;
  includes new orientation regressions plus intro, gallery, journeys and four-width
  UI cases at360/390/768/1280px. Controls, native touch scrolling, reduced motion,
  color links, fullscreen, labels and lab charts retain their existing behavior.
- A separate browser audit compared **4258 source-to-display decisions** against the
  reviewed metadata: zero mismatches. This checks the lookup, not4258 simultaneous
  rendered screenshots. Actual pages were visually inspected at390/1280px.
- `make architecture`: zero violations, five pre-existing explicit adapter exceptions.
  `make secrets` and `git diff --check` passed. No public image asset changed.
- Only owned test servers, the exact random test schema and synthetic credentials
  were removed; original services retained. Main frontend remained HTTP200.
- No paid calls, backend-suite rerun, live-model evaluation, public deployment,
  physical Safari/Firefox verification or publication in the implementation stage.

## Authorized publication

The user's subsequent request explicitly authorizes committing and pushing this
completed image-orientation batch on `design/ui-polish-20261208-040055`, based on
published9054ee1. Fresh publication fetch confirmed0/0 at9054ee1; staging was empty
and all pending files belonged to this task. Include this report/shared memory
with the implementation and preserve the established primary/co-author attribution.
Use normal push, verify the resulting remote SHA and retain the canonical/backup
refs unchanged. Fresh publication checks cover architecture, worktree/staged
credential scans and whitespace. The51-unit/66-browser/build results above are
actual implementation evidence, not rerun or expanded for publication. No new
runtime/data change, paid call, merge, deployment or CI-success claim is included.
This permission covers this completed batch, not future automatic publications.
