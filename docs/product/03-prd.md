# PulseFeed v1 — Real-Time Personalization & Feed Ranking API

**Author:** Kiran Hiremath  
**Date:** 2026-12-20  
**Status:** Draft — Stage 2/4 (Planning & Solution Review)

---

## 1. Hypothesis

We believe giving product teams (10K–500K MAU content, community, and live-event apps) a single-container, evaluation-backed feed ranking API with safe JSON ingestion and sub-50ms serving will cut integration time from weeks to under one hour and lift feed click-through rate (CTR) by **10%–20%** over a chronological/popularity baseline within 30 days of deployment.

---

## 2. Problem

- **Who:** Engineering leads and PMs at content, media, creator, and live-event apps (10K–500K MAU) without a dedicated ML ranking team.
- **Pain:** Feeds default to static chronological or global popularity lists, depressing repeat engagement when content volume grows. Evaluating alternatives forces a bad trade-off:
  - *Managed SaaS* (Algolia Recommend ~$0.50–$0.60/1K req; Recombee jumping $99 → $1,699/mo) creates steep mid-tier billing cliffs and vendor lock-in.
  - *Self-hosted OSS* (Gorse) requires operating multiple stateful services (master, worker, Redis, SQL DB) before serving a single recommendation.
- **Evidence status:** `[NEED: 10–12 primary user interviews per 02-user-research.md]`. Market pricing cliffs and Gorse architectural overhead are verified in [`01-market-research.md`](01-market-research.md).
- **Cost of inaction:** Teams delay personalization for quarters, bleed D7/D30 retention to algorithmic social feeds, or lock into expensive annual SaaS contracts prematurely.

---

## 3. Strategic Fit

- **Why now:** Headless, API-first personalization is growing at 22%–36% CAGR (2026); CPU-efficient TF-IDF + recency hybrid models let teams launch with predictable low hosting cost before needing GPUs.
- **Moat (over time):** Not the algorithm alone — the moat is **(a)** first-party behavioral event pipelines captured cleanly from day one, **(b)** reproducible offline evaluation gating every release, and **(c)** zero-trust K8s deployment templates engineers trust in regulated/VPC environments.
- **Differentiation vs. generic LLM wrappers:** Deterministic, bounded-latency (`<50ms` p95) ranking over structured interaction graphs with zero hallucination risk, zero token bills per feed load, and reproducible regression tests.

---

## 4. Non-Goals (v1)

- **NOT** building a full CMS, video hosting platform, or social auth layer.
- **NOT** shipping league-specific schemas, scraped feeds, or non-commercial datasets (MovieLens, MIND, or restricted hackathon dumps).
- **NOT** deploying GPU/LLM rerankers in v1 — CPU-fast deterministic ranking must first beat popularity on offline `NDCG@10` / `Recall@10`.
- **NOT** building multi-region active-active failover or SSO/SAML in v1 (tracked for Enterprise tier post-PMF).
- **NOT** building native iOS/Web SDKs before validating REST contract adoption with 3–5 design partners.

---

## 5. Solution (v1 Scope)

### User Flow

```text
Raw JSON/JSONL Events (first-party or KuaiRec CC-BY 4.0)
        │
        ▼  [1] data_pipeline.py (O(n) streaming ETL)
Validated JSON Artifact (no pickle)
        │
        ▼  [2] PulseFeed API startup load + LRU cache (1024)
GET/POST /v1/recommendations?user_id=<id>&limit=<1..50>
        │
        ▼  [3] Response + X-Request-ID + X-Response-Time-Ms
Client App (Android / Web / Backend)
```

### Core Requirements (User Stories)

1. **As an app engineer**, I can run one container (`docker compose up`) and get ranked recommendations in under 5 minutes without standing up Redis or a separate database.
2. **As a data/ML engineer**, I can build a validated index from streaming JSON/JSONL events and run an offline evaluation harness comparing **hybrid TF-IDF + recency** against a popularity baseline using `NDCG@10` and `Recall@10`. *(TF-IDF + eval harness planned next PR)*
3. **As a backend engineer**, I can pass a correlation `X-Request-ID`, enforce hard `limit` bounds (`1..50`), and receive deterministic fallback results for unknown/cold-start users.

### AI / Ranking Behavior Specification (Input → Output & Edge Cases)

| # | Input | Expected Output / Behavior |
| --- | --- | --- |
| 1 | `GET /v1/recommendations?user_id=demo_user&limit=3` | `200 OK`, top 3 personalized items sorted by rank + lexical tie-break, `source: "personalized"` |
| 2 | `POST /v1/recommendations {"user_id":"new_user","limit":5}` | `200 OK`, top 5 globally popular items, `source: "popular_fallback"` |
| 3 | `GET /v1/recommendations` (missing `user_id`) | `400 Bad Request`, explicit error detail |
| 4 | `GET /v1/recommendations?user_id=demo_user&limit=500` | `422 Unprocessable Entity` (hard cap `<= 50`) |
| 5 | `GET /v1/recommendations?user_id=   &limit=3` | `400 Bad Request` (whitespace-only ID rejected) |
| 6 | Duplicate event rows in JSONL ETL | Deduplicated cleanly via sets; popularity counter increments deterministically |
| 7 | Malformed JSON index file at startup | Fail fast with `ValueError` (never serve corrupt state) |
| 8 | Missing index file with `REC_API_ALLOW_SAMPLE_DATA=false` | Fail fast with `RuntimeError` so K8s blocks traffic |
| 9 | Same `user_id` + `limit` queried repeatedly | Served from bounded `lru_cache(maxsize=1024)` with identical order |
| 10 | Caller sends `X-Request-ID: abc-123` | Response echoes `X-Request-ID: abc-123` + `X-Response-Time-Ms` |
| 11 | Caller sends 500-char `X-Request-ID` | Overlong header ignored; safe 32-char UUID4 hex generated |
| 12 | Legacy `GET /?userid=demo_user&limit=1` | `200 OK`, backward-compatible payload |
| 13 | User follows entity with zero mapped items | Graceful fallback to `popular_fallback` (never returns empty list if popular exists) |
| 14 | `GET /healthz` during startup/traffic | `200 OK` liveness signal |
| 15 | `GET /readyz` before index load completes | `503 Service Unavailable` until index is ready |

*(Evaluation dataset: **KuaiRec CC-BY 4.0** for offline ranking benchmarks; **RetailRocket CC-BY 4.0** for implicit event streams.)*

---

## 6. Success Metrics

| Metric | Type | Baseline | Target | Timeframe |
| --- | --- | --- | --- | --- |
| Offline `NDCG@10` lift vs. popularity baseline (KuaiRec) | Primary (quality) | `[NEED: run baseline]` | `+15%` relative | Before v1.1 release |
| Offline `Recall@10` lift vs. popularity baseline | Secondary | `[NEED: run baseline]` | `+10%` relative | Before v1.1 release |
| Feed CTR lift on pilot app | North Star (customer) | `[NEED: pilot baseline]` | `+10%–20%` relative | 30 days post-pilot |
| Time to first ranked response (Docker quickstart) | Adoption | `[NEED: measure]` | `< 5 minutes` | v1 launch |
| Serving latency (p95) | Guardrail | `[NEED: load test]` | `< 50 ms` | Continuous |
| Container memory footprint | Guardrail | `256Mi` limit | `< 180Mi` steady-state | Continuous |
| Error rate (`5xx`) | Guardrail | `0%` | `< 0.1%` | Continuous |

---

## 7. Rollout Plan

1. **Phase 0 (Current):** Stateless REST API + JSON ETL + hardened Docker Compose stack + synthetic generator.
2. **Phase 1 (Offline Eval Gate):** Add TF-IDF + recency hybrid ranker + `eval.py` benchmark on KuaiRec (CC-BY 4.0). Ship only if it beats popularity baseline.
3. **Phase 2 (Design Partner Pilots — 2–3 apps):** Shadow mode (0% user impact) → 10% A/B → 50% → 100% gated on zero guardrail breaches for 14 days.
4. **Rollback:** Revert container image tag to prior immutable SemVer release; `REC_API_ALLOW_SAMPLE_DATA=false` + `/readyz` prevent bad artifacts from receiving traffic.

---

## 8. Open Questions

| # | Question | Owner | Target |
| --- | --- | --- | --- |
| 1 | `[NEED: interview data]` Will 10+ target teams pay $199–$999/mo vs. self-hosting Gorse? | Founder / PM | +2 weeks |
| 2 | `[NEED: brand decision]` Finalize Android package rename `com.mlbfanconnect.app` → `com.pulsefeed.app` once Firebase project is re-registered. | Founder / Eng | Next sprint |
| 3 | `[NEED: benchmark]` Exact p95 latency and RAM at 100K items / 100K users under `256Mi` pod limit. | Eng | Phase 1 |
| 4 | `[NEED: legal]` Confirm attribution snippet format if redistributing any CC-BY 4.0 benchmark results. | Founder | Phase 1 |
