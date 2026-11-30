# Reliability delivery — five ordered stages

User authorized all five stages on 2026-11-28, with verification after each stage.
No commit/push authorization. Preserve pre-existing uncommitted advisor/RAG work.

1. Correctness: reproduce H1–H4; preserve unrelated mandatory limits; validate
   semantic source evidence; deterministic ordinal/name resolution; validated state
   and full prior result snapshots; prevent evidence/context failures losing cards.
2. Retrieval/ranking: expand actual-catalog evaluation with explicit judgments and
   hold-out groups; compare same-recipe text representations; separate technical
   and visual channel weights; preserve CLIP vectors and SQL authority. Adopt a
   text model only if measured evidence supports it; document limitations honestly.
3. Performance/code: common LangChain client; show valid cards before optional AI
   explanation; deterministic numeric questions; bounded caching and context.
4. Evaluation: Persian real-provider cases with limited calls, repeatable mocked
   regressions, relevance/constraint/cost/latency reports; no invented human labels.
5. Production controls: AI-specific budgets/rate/concurrency limits, short database
   transactions with race/idempotency protection, isolated load tests, privacy-safe
   metrics, scheduled expiry cleanup, versioned image-content refresh.

Progress and actual checks belong in the existing feature sections of MEMORY.md.
The audit reproduction suite initially failed all10 cases, confirming the defects.

All five implementation stages completed locally, including E5 text adoption after
the112-case experiment. Final source paths, actual per-stage tests and limitations:
[delivery report](ai-reliability.md), `MEMORY.md`.254 backend/32 frontend tests passed;
real Metis and deferred HTTP smoke completed; isolated load and desktop/mobile checks
passed. Docker/public capacity and human relevance remain external validation, not
claimed completion. No commit or push performed.
