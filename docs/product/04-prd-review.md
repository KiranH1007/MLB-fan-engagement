# PRD Review: PulseFeed v1

| Field | Value |
| --- | --- |
| **Document Reviewed** | [`03-prd.md`](03-prd.md) — PulseFeed v1 |
| **Reviewer** | Self-Audit (Amazon PRFAQ / `prd-review` v3.0 rubric) |
| **Review Date** | 2026-12-20 |

*Status key: `✅` Yes · `⚠️` Partial · `❌` No*

---

## 0. Opening & Framing

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 0.1 | Headline states customer benefit, not internal project name | ⚠️ | Title names product + category (`PulseFeed v1 — Real-Time Personalization & Feed Ranking API`); tighten into outcome headline before exec pitch. |
| 0.2 | First paragraph names customer, problem, and transformation | ✅ | Hypothesis clearly specifies 10K–500K MAU apps, sub-50ms serving, integration speed, and CTR lift. |
| 0.3 | Free of hype ("revolutionary", "game-changing", "next-gen") | ✅ | Buzzword-free; removed "middleware" jargon. |
| 0.4 | Customer perspective throughout | ⚠️ | Good in Problem/Metrics; Solution still leans slightly technical (API/K8s framing) — acceptable for dev-tool buyers. |

## 1. Problem & Customer

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 1.1 | Problem validated with real customer data/research | ❌ | Zero primary interviews (`n = 0`). Correctly flagged with `[NEED: ...]` rather than fabricated. |
| 1.2 | Pure pain statement (no embedded solution) | ✅ | Pricing cliffs and Gorse operational complexity described cleanly. |
| 1.3 | Quantified negative impact | ⚠️ | Competitor pricing quantified; customer lost-retention/hours-wasted still unmeasured. |
| 1.4 | Persona distinguishes buyer vs. user | ⚠️ | Defined in `02-user-research.md`; summarize explicitly in PRD Section 2. |
| 1.5 | Urgency / why now | ✅ | Market CAGR (22%–36%) and first-party data shift documented. |
| 1.6 | Existing alternatives evaluated | ✅ | Algolia, Recombee, Shaped, AWS, and Gorse analyzed with real pricing. |
| 1.7 | Moat defined | ✅ | First-party event graph + eval gate + VPC trust. |
| 1.8 | Differentiated from ChatGPT / commodity wrappers | ✅ | Deterministic `<50ms` graph/TF-IDF ranker, zero per-request LLM token cost. |
| 1.9 | Validated demand signal (quotes, pilots, waitlist) | ❌ | Pre-validation; must secure 2–3 design-partner pilots before major buildout. |

## 2. Solution & AI Design

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 2.1 | Crisp core value proposition | ✅ | 1-sentence testable hypothesis + clear flow diagram. |
| 2.2 | Addresses every raised pain point | ✅ | Single container beats Gorse ops burden; predictable pricing beats SaaS cliffs. |
| 2.3 | Benefit language vs. architecture dump | ⚠️ | Mostly clear; keep deep K8s details in `docs/ARCHITECTURE.md`. |
| 2.4 | Visual user flow (`input → processing → output`) | ✅ | ASCII pipeline diagram included. |
| 2.5 | Core requirements in user-story format | ✅ | 3 concise stories covering engineer, ML, and backend needs. |
| 2.6 | Choice of ML vs. simpler baseline justified | ✅ | Explicit non-goal against premature GPUs/LLMs; TF-IDF + recency first. |
| 2.7 | AI failure modes addressed | ✅ | Cold-start fallback, malformed artifact fail-fast, bounded cache, deterministic tie-breaks. |

## 3. Metrics & Success

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 3.1 | North Star metric defined | ✅ | Pilot feed CTR lift (`+10%–20%`). |
| 3.2 | Customer-recognized primary metric | ✅ | CTR lift + time to first response (`<5 min`). |
| 3.3 | Every primary metric has baseline AND SMART target | ⚠️ | Targets are SMART; baselines marked `[NEED: ...]` pending benchmark & pilot. |
| 3.4 | Leading & lagging indicators | ✅ | Offline `NDCG@10` / quickstart time (leading) vs. pilot CTR (lagging). |
| 3.5 | Secondary metrics included | ✅ | `Recall@10` included. |
| 3.6 | Anti-metrics / guardrails stated | ✅ | p95 latency `<50ms`, memory `<180Mi`, `5xx <0.1%`. |
| 3.7 | Launch criteria defined | ✅ | Must beat popularity baseline offline + 14-day guardrail hold in pilot. |
| 3.8 | Metric ownership & tracking method | ❌ | Add explicit owner + telemetry tool (e.g. OpenTelemetry/Prometheus) once pilot starts. |

## 4. Prioritization & Roadmap

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 4.1 | Components broken down with risk | ⚠️ | High-level phases exist; add explicit per-component risk table in Phase 1. |
| 4.2 | ML feasibility & data availability | ✅ | CC-BY 4.0 datasets (KuaiRec, RetailRocket) verified; non-commercial datasets excluded. |
| 4.3 | MVP narrowed with rationale | ✅ | Clear Non-Goals section prevents scope creep. |
| 4.4 | Phased roadmap (`Phase 0 → 2`) | ✅ | Sequenced with clear exit gates. |
| 4.5 | Linked back to risks | ✅ | Shadow mode + eval gate before live traffic. |

## 5. AI Evaluation & Prompt Strategy

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 5.1 | Eval approach (datasets, ground truth, cadence) | ⚠️ | KuaiRec/RetailRocket selected; `eval.py` script not yet written. |
| 5.2 | Accuracy vs. baseline | ✅ | Measured relative to popularity baseline (`+15%` NDCG@10 target). |
| 5.3 | Prompting strategy | N/A | Non-LLM retrieval/ranking system in v1. |
| 5.4 | Feedback iteration loop | ⚠️ | Needs `POST /v1/events` ingestion spec in v1.1. |

## 6. Responsible AI

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 6.1 | Accountability, Transparency, Fairness, Reliability | ⚠️ | Reliability/determinism strong; add popularity-bias / filter-bubble monitoring note for v1.1. |
| 6.2 | Human-in-the-loop / fallback paths | ✅ | Safe fallback to popular items + immutable rollback. |
| 6.3 | Sensitive use cases & mitigations | ✅ | Excluded restricted/scraped datasets; zero PII in sample data. |

## 7. Pricing & Business Case

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 7.1 | Infra + ongoing cost breakdown | ❌ | Add unit-cost estimate ($/1M requests on CPU pods) after Phase 1 load test. |
| 7.2 | Pricing model & revenue scenarios | ⚠️ | Directional tiers noted in `01-market-research.md`; model ARR scenarios post-interviews. |
| 7.3 | Accuracy vs. cost tradeoff | ✅ | Explicitly chooses CPU-fast hybrid over expensive GPU/LLM reranking. |
| 7.4 | Directional pricing recommendation | ✅ | Open-core free self-host; $199/mo Growth → $999/mo Scale → VPC Enterprise. |

---

## Overall Verdict

| | |
| --- | --- |
| **Rating** | **Needs Work** *(engineering spec is strong; customer validation & baseline numbers are missing)* |
| **Top Strengths** | 1. Honest licensing & dataset discipline (KuaiRec/RetailRocket CC-BY 4.0 vs. excluded non-commercial datasets).<br>2. Concrete 15-row AI input/output behavior matrix and crisp Non-Goals.<br>3. Clear differentiation vs. Algolia/Recombee/Gorse with verified market data. |
| **Top Gaps** | 1. **Zero primary user interviews (`n = 0`)** — do not build multi-tenant SaaS billing until 10–12 interviews validate willingness to pay.<br>2. **No measured offline baseline yet** — implement `eval.py` and benchmark KuaiRec/synthetic data to fill `[NEED: run baseline]` cells.<br>3. **Missing unit-economics sheet** — run a quick load test to quantify $/1M requests under `256Mi` pods. |
| **Next Step** | Run 10–12 discovery interviews per [`02-user-research.md`](02-user-research.md) **in parallel** with building Stage 1 TF-IDF + `eval.py` benchmark in `services/recommendation-api/`. |
