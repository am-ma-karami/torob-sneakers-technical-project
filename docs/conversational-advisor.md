# Conversational shoe advisor — historical initial delivery

> Current behavior and source map: [agentic engineering](agentic-engineering.md)
> and [architecture](architecture.md), reviewed 2026-12-17. State is schema3;
> guided discovery can search without confirmation and caps clarification at three
> questions. The extended graph, native search-tool proposal, typed semantic memory
> and E5/CLIP policy supersede the initial contracts below. Legacy confirmation
> remains supported. The following plan/results describe the November28 delivery,
> not current schema, release quality, retention or transaction implementation.

The later [RAG report](agentic-rag.md) is another dated implementation checkpoint;
use current source and the current guides above when describing present behavior.

Scope of the initial delivery: feature1, a guided multi-turn advisor in /finder. Advanced and hybrid searches
continue using the existing endpoint. GPT-6 Luna/Metis interprets text through
LangChain; a LangGraph StateGraph routes interpretation, merge, clarification,
review and confirmed retrieval. SQL/CLIP/deterministic ranking remain authoritative.

## Ordered delivery plan

1. Inspect existing search contracts, tests, schema/provenance and current Git state.
2. Pin compatible langgraph and langchain-openai dependencies without upgrading the
   existing application stack; test the Metis JSON/parameter adapter.
3. Add migration006 for expiring anonymous advisor sessions: hashed bearer cookie,
   server-owned JSON state, optimistic revision and idempotent turn request IDs.
4. Implement graph nodes. Extract only current-turn additions with quoted evidence;
   preserve earlier hard constraints. Ask about activity if absent, then preferences
   if absent; explicit no-preference answer is allowed. Conflicts/unsupported claims
   block search until resolved or explicitly removed. Always review before search.
5. Reuse the shared recommendation service with validated intent; never make a
   second intent call at confirmation, generate SQL, relax conditions, or re-embed.
6. Implement API and advisor-only conversation UI with editable draft, suggested
   replies, requirement review, confirm, restart, retry, expiry and refresh resume.
7. Test migration, isolation, expiry, stale revisions, duplicate turns, provider
   failures, no dropped constraints, controlled graph branches and real retrieval.
8. Validate frontend/build/lint and desktop/mobile journeys, migrate locally after a
   private backup, smoke-test actual Metis conversation, update MEMORY with results.

Acceptance: incomplete needs ask a useful question; specific needs go directly to
review; no catalog search before explicit confirmation; later answers preserve
prior requirements; errors do not overwrite known state; refreshed pages resume;
other clients cannot access a thread; repeated HTTP submission does not call AI
or retrieval twice; manual/hybrid/category/detail/comparison remain functional.

Initial non-goals (Q&A/comparison are now extended in agentic-rag.md): purchase agent, external
web tools, negative-brand filtering and preference-learning (future features2–5).
No medical promises or invented availability/metrics. Unknown unsupported requests
must be clarified rather than silently discarded.

Execution is complete locally; architecture decisions and actual verification follow.

## Delivered architecture — 2026-11-28

All eight plan steps above have been executed locally. The application uses
`langgraph==1.2.24`, `langchain-openai==1.8.5` (LangChain Core/ChatOpenAI) with pinned
transitive dependencies in requirements.lock. Existing package versions were kept;
no full autonomous-agent harness or LangSmith service is needed. Tracing is explicitly
disabled around graph/model invocation to avoid exporting anonymous conversation text.

Per-turn graph: START → interpret → merge → decide → END, or, only for a valid
confirmation, START → recommend → END. The decide node chooses collecting,
clarifying, conflict or review; successful confirmation moves to results.

- `services/advisor_intent.py`: one LangChain structured-output call per free-text
  message, using existing Luna-compatible completion-token/low-reasoning settings.
  It receives previous structured needs and the current question as context, but
  may extract only current-message additions. Existing source-quote/unit/ontology
  validation remains mandatory. JSON mode was verified with the actual Metis API.
- `services/advisor_graph.py`: bounded StateGraph with explicit routing, schema
  version1, original hard-constraint preservation, supported preference choices,
  conditional questions, optional no-preference text/choice, requirement review,
  explicit conflict resolution and removal. No autonomous LLM loop or generated SQL.
- `services/advisor.py`, `repositories/advisor.py`, `models/advisor.py`: server-owned
  turn-boundary PostgreSQL JSONB persistence, cookie authentication and concurrency.
  This is application-managed persistence of completed graph turns, **not** native
  LangGraph per-node checkpointing/interrupt resume. Mid-turn failure rolls back to
  the last committed turn; an already-completed request can be replayed idempotently.
- `services/recommendations.py`: internal validated_intent hook reuses existing SQL
  filtering, eligible-ID CLIP retrieval, deterministic scores and final validation.
  This hook is not exposed as a client-supplied intent override. Confirmation does
  not make another model call. No vector/schema/model changes to product embeddings.
- `components/finder/AdvisorWorkspace.tsx`, `advisor.css`, `lib/advisor.ts`: advisor-only
  conversation UI; reviewed/removable chips, explicit confirmation, retry/reset,
  reload resume and shared FinderResults/ShoeCard/comparison behavior. `Finder.tsx`
  keeps advanced/hybrid forms separate. Shared presentation labels moved into
  `lib/searchLabels.ts`. An unmounted advisor cannot clear a newer mode's draft.

## HTTP contract

Same-origin cookie-based access; no account or client-supplied conversation state.

`GET /api/advisor/session`: return current conversation, or create an empty one and
set an opaque HttpOnly/SameSite=Strict cookie scoped to /api/advisor. Production
cookies use Secure. Cross-site browser requests are rejected. All responses/errors
are no-store. Cookie tokens are stored only as SHA256 hashes, never logged.

`POST /api/advisor/turn`:

```json
{"request_id":"a fresh UUID","version":0,"action":"message","message":"برای دویدن کفش می‌خوام"}
```

Actions: message (max400 chars), choice (server-offered ID), confirm (review only),
reset (erase transcript/needs/results and start fresh). Request ID + exact payload
makes the latest turn replayable; same ID/different payload or stale revision409.
Unknown session/expired410. Invalid shape422, untrusted origin403, provider failure503.
There are no automatic paid-call retries. A NOWAIT row lock prevents two concurrent
turns from spending twice; 409 reloads current state and asks the user to review.

Response: version, phase, messages, question (kind/text/choices), requirements
(hard_filters/preferences/unsupported_requirements), conflicts, optional shared-engine
result, result_at, expires_at (UTC), turns_remaining. Internal prompt, bearer/hash,
provider bodies and source evidence are never returned. Public state cannot be posted
back as trusted state. Expiry is fixed24h; limit24 accepted actions, transcript bounded
to32 messages and merged evidence20 entries. Reset permits a new bounded conversation.
Expired rows cannot be accessed and are purged in batches100 when a new session is
created. Physical deletion is opportunistic, not a scheduled retention job; production
operations should schedule cleanup if a strict physical-deletion deadline is required.

## Behavior and limits

Activity is asked only if both category and intended usage are absent. A preference
question is asked if there is no supported distinguishing preference/numeric bound;
plain walking/jogging usage alone is not treated as enough personalization. Users
can explicitly choose/type no preference and continue. Specific queries go directly
to review, without redundant questions. All searches require explicit confirmation.

Old mandatory constraints are intersected, not silently relaxed. Conflicting brand,
category or impossible numeric interval requires choosing previous versus replacement;
removing a chip is explicit. Looser numerical prose alone does not relax an earlier
limit: use the remove control/review or start fresh. New opposite supported soft
preferences may replace their earlier values. Unverifiable mandatory claims block
review until explicitly omitted or reset. Questions are deliberately guided/coded,
not a free-form medical or general-purpose assistant. Product comparison discussion,
retailer tools, arbitrary negative filters and learned user profiles remain future work.

Restored results are the snapshot from the last confirmed search, labeled as such;
they are not a claim of current retail inventory. Runtime model variability, external
photo CDN availability and the existing scoring/CLIP relevance limits still apply.

## Historical initial-delivery verification

- Full backend: **197 passed**, three existing Alembic deprecation warnings. New
  `tests/test_advisor.py` covers graph branches, explicit confirmation, real fixture
  retrieval, preservation/removal/conflicts, unsupported claims, retry/version guards,
  failures, isolation/expiry, origin checks, turn cap, row-lock conflict and bilingual
  schema adapter. Migration006 matches model metadata in the populated migration test.
- Ruff and mypy passed (60 source modules); pip check found no broken requirements.
- Frontend: **32 unit tests**, ESLint, TypeScript and production build passed. Existing
  large Three.js chunk warning remains.
- **24 desktop/mobile browser cases passed in three batches:**14 new advisor/hybrid
  flows,2 late-response/unmount cases,8 catalog/manual/store/comparison regressions.
  Actual Metis conversations clarify, preserve250g, confirm, return9 eligible cards,
  and resume after refresh. Lost-response retry keeps the same version/one user turn.
  Error tests alone use controlled responses. 375px/landscape/reduced-motion checks
  passed; desktop and mobile screenshots were inspected.
- Additional real English API smoke: interpretation200/review (~4.67s), confirmation
  200/ok/9 results (~4.54s), every result<=250g; transcript reset after this probe.
  Small smoke tests do not establish general relevance or intent accuracy.
- Private pre-migration pg_dump was checked using pg_restore --list. Local Alembic
  is now006; unchanged counts:1167 shoes,27048 metrics,3845 variants,13070 offers,
  2334 product vectors. No product data import/re-embedding occurred.

The implementation remains local/uncommitted until explicitly authorized. To run on
another checkout: install requirements.lock, apply `alembic upgrade head`, retain
backend-only Metis configuration and existing CLIP cache/vector setup, then start
backend/frontend and select the middle advisor card on /finder.

Primary references: [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api),
[LangChain model interfaces](https://docs.langchain.com/oss/python/langchain/models),
[ChatOpenAI integration](https://docs.langchain.com/oss/python/integrations/chat/openai).
