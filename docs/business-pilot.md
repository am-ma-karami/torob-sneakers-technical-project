# RAD buying pilot

## Scope and evidence

The first segment is a **hypothesis**: everyday and walking buyers seeking better
value. The30 exact catalog IDs in app/content/buying-pilot.json are a manually
selected research cohort:15walking/15everyday, including several currently linked
models and lower-price candidates worth researching. Selection is not demand data,
a cheapest-market claim, or a recommendation that those shoes suit everyone.
The report validates canonical category/identity against the actual database.

The initial target is27/30models with at least one fresh eligible domestic listing,
and three distinct fresh retailers per model. Three retailer IDs are not proof of
independent companies. Target values are planning choices requiring validation.
Only after10models have fresh prices is a lower-third sample price ceiling shown;
its population is this cohort, not all Iranian shoes or shoppers.

## Operating the priority queue

The [current hourly maintenance](source-maintenance.md) rotates across all reviewed
mappings, up to80 Iranian then20 foreign listings per cycle. The30-model cohort is
a tie-break priority, not an exclusive filter. Sources without links stay in
research queues. Do not infer missing stock from failed captures. The dataset panel
shows per-model source/refresh/retailer/size gaps and actual price sample size.
Manual source expansion still requires exact generation, edition and color review.
Do not replace 788 source gaps with search URLs or invented observations.

## Customer discovery before expanding

Interview10–15actual everyday/walking buyers. This is a proposed sample, not completed
research. Recruit through an approved channel and obtain permission before recording.
Ask about their last real purchase, use/budget/size, authenticity expectations,
returns, how prices were compared and what blocked their decision. Have each try
one realistic task on RAD. Record task completion, source accuracy, questions asked,
time to decision and reasons for rejection. Avoid steering participants to praise AI.
Keep personal identifiers/transcripts private and follow an agreed retention policy.

Go/no-go should consider repeated need and observed completion, not interview
compliments or catalog size alone. An initial proposal is80% of these pilot tasks
reaching a genuinely appropriate purchasable option within3clarification requests.
A small convenience sample does not establish a population conversion rate.

## Merchant partnership package

Candidates based on existing source coverage include RedKicks, Nikooshoes, Padoon,
Mahabadkatoni and Katoniify. These are prospects, not partners or endorsements.
No message was sent and no commercial agreement exists from this implementation.
First verify local inventory, responsiveness, exact-item data and returns.

Prepared outreach draft, to send only after choosing the recipient and approving it:

> سلام. ما در راد به کاربران کمک می‌کنیم کفش متناسب با نیازشان را پیدا کنند و
> پیشنهادهای خرید را با قیمت، سایز و اطلاعات کیفیت مقایسه کنند. برای یک پایلوت
> محدود علاقه‌مندیم موجودی و قیمت محصولات شما را از فایل استاندارد دریافت کنیم.
> اطلاعات فروشنده با منبع و زمان دریافت نمایش داده می‌شود. در این مرحله تعهدی
> دربارهٔ تعداد مشتری یا فروش نمی‌دهیم. آیا امکان بررسی نمونهٔ فایل و شرایط
> همکاری وجود دارد؟

Ask for an authorized contact, data-sharing permission, update frequency, SKU/model
mapping, inventory by size/color, explicit toman prices, quality statement provenance,
shipping scope, delivery estimate, return policy and correction SLA. Verify these
before labeling any source a partner. Avoid individual sales contacts in Git.

## Seller data contract

The CLI app.importers.partner_feed consumes UTF8 JSONL,1..1000rows/max10MB.
Dry-run is the default; `--apply` is explicit. It uses existing source-scoped
ShoeStoreLinks identities and validates operator-approved domains. Incoming files
cannot grant trust, remap a shoe to a different generation, sponsor placement or
retire offers missing from a partial file. Exact variants must already exist and
be explicitly mapped. The title or URL must contain the normalized exact canonical
model marker as well as compatible edition qualifiers. Ambiguous translated titles
without such a marker are rejected for independent mapping review; no automatic
transliteration/matching is claimed. Local-stock-review exceptions remain blocked.

Required fields are shoe_id,shoe_name,brand,retailer_id,retailer,url,product_title,
price_toman,checked_at(timezone-aware),availability. Optional fields are variant_key,
inventory(size,size_system,width,availability),seller_quality_statement,
shipping_cost_toman,shipping_scope,return_policy_url,return_window_days,delivery_days_max.
Shipping is not implicitly free. Complete shipping totals require an explicit
nationwide quote captured within24hours and fresh underlying price/conversion.
Destination-specific or stale quotes stay out of totals. Delivery/returns remain
seller statements, not RAD guarantees. Return-policy links must use approved hosts.

A seller quality statement is stored as seller evidence, not independent
certification. Feed records must be reviewed against the canonical model before
running the importer. Older snapshots cannot replace newer offers. Preserve raw
source files and source permission receipts privately; do not put real feeds in Git.

```sh
PYTHONPATH=backend .venv/bin/python -m app.importers.partner_feed /private/path/feed.jsonl
# Only after inspecting the dry-run and exact identities
PYTHONPATH=backend .venv/bin/python -m app.importers.partner_feed /private/path/feed.jsonl --apply
```

## Comparable buying and reference specifications

Product pages expose existing deterministic size(EU), mapped-variant and fresh-stock
filters, plus seller-quality filtering from the latest reviewed, unexpired product
statement. A low price or foreign-source estimate cannot pass a seller-declared
original/master/high-copy filter. Missing exact size/variant data is not treated as a match. Model-level offers
may disappear under an exact filter, which is correct. The lab data concerns the
reference model and does not certify performance of the seller's replica edition.

Listings show a total including shipping only when the explicit quote can be used.
Public structured reports for wrong price, missing stock and wrong item never
automatically alter seller observations; independent review is required.

## Product metrics and privacy

Migration012 adds server-observed product outcomes;013adds structured feedback.
No raw query, chat, IP, user-agent or customer contact is recorded in these tables.
DNT/GPC and administrator traffic are excluded. Thirty-day bounded retention is
performed by the existing maintenance worker. Requests are not unique people.

- The request outcome is derived server-side from returned canonical IDs and current
  eligible domestic offers; a client cannot submit a buyable success flag.
- Search/advisor final responses, zero-candidate responses, clarification turns and
  response p50/p95 are reported separately. These are response latencies, not the
  entire user's decision time.
- Fresh-offer click admission checks the actual clicked listing, not another offer
  for the same model. A click is not a purchase and affiliate attribution is absent.
- Helpfulness is voluntary self-reported feedback. The latest helpful/unhelpful vote
  per anonymous browser/day/target is counted; it is not representative satisfaction.
- Price/stock/product complaints are unverified user reports. Counts have distinct
  labels and cannot fabricate canonical inventory or verified completed purchases.

The protected /admin/analytics/product endpoint and dataset panel expose aggregates,
not visitor hashes or request records. Failure of telemetry must not break search
or redirect. Feedback failures are shown explicitly; opt-out feedback is not falsely
reported as saved. Tests block real inference and use isolated schema fixtures.

## Revenue experiments and neutrality

Revenue is not activated and no conversion/revenue is fabricated. First test whether
merchants value qualified referrals. A later written affiliate agreement must define
attribution, returns/cancellations, reconciliation and who confirms the purchase.
A referral click without confirmation cannot be called a sale or commission.

Existing organic ordering uses evidence/price, and contains no paid placement.
Seller-feed schema rejects payment/sponsorship fields. Any future sponsored slot
needs an explicit visible label and separate placement contract. It must not change
technical Match Score or disguise ads as objective recommendations. Do not promise
traffic, ROI or a commission rate before obtaining evidence and actual agreement.

Shared production database, encrypted off-host backup, real merchant contracts,
independent customer interviews and purchase attribution require actual operator
accounts/participants/agreements. They are not established by this code delivery.

## Observed delivery results, December17

- Fresh buyable pilot models5/30 before,17/30 after.60bounded source pages captured;
  47validated observations applied,12ambiguous product-offer pages and1unavailable
  source left untouched. Total fresh domestic models41;379linked/788gaps unchanged.
  Zero pilot models currently meet the three-fresh-retailer objective. These gaps
  remain visible; no sourced inventory/quality is fabricated.
- Private seller feed CLI and schema prepared, no real merchant feed or agreement
  received. No outreach sent, no commission activated, no purchase/revenue reported.
- 891backend/tool tests/82.39s and74frontend tests passed. Initial tests found a
  duplicate visitor-cookie bug; caching the anonymous hash per request fixed the
  shared view/click identity and all related privacy/count tests passed.
- Architecture caught a new repository-to-service dependency in quality filtering;
  moved shared source-fact eligibility into core.offer_quality, then reran the full
  tests. Final zero architecture violations; no exception/guard was weakened.
- Final free evaluation205/205/0paidcalls gatePASS, with old gold/splits retained.
  No paid model calls in this business task; previous actual-provider timeout run
  remains incomplete and is not promoted to a new live-quality certificate.
- Ruff, mypy139files, ESLint, TypeScript/build, credential and whitespace checks pass.
  Vite reports main545.20kB/orbit626.69kB chunk size warnings. No loading-speed or
  conversion improvement is inferred from these builds.
- Real product page390/1440, DNT1: filters loaded/no JS errors/no horizontal overflow.
  Admin pilot browser used controlled authentication/responses with actual aggregates;
  no real user events/votes were manufactured. API auth/CSRF/origin/dedup/opt-out are
  separately tested. Current new metrics have no real event/feedback sample yet.
- Forward migrations012/013 applied; doctor-db confirms013,1167models,pgvector0.8.7.
  Private complete backup verified at .local/backups/20261216T223047Z-2e23a0fd.
  Main backend and frontend remain local, no production deployment or Git publication.

The final importer-only title/URL marker hardening was followed by8focused tests,
mypy and a new complete205-case free run. Persian EU-size input is normalized to
Latin digits before filtering; the request-contract UI test covers۴۲->42. No new
paid/live evaluation was authorized or executed in this task.
