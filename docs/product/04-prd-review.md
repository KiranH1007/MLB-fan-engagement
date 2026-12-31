# PRD Review: ArenaClub v1

| Field | Value |
| --- | --- |
| **Document Reviewed** | [`03-prd.md`](03-prd.md) — ArenaClub v1 |
| **Reviewer** | Self-Audit (Amazon PRFAQ / `prd-review` v3.0 rubric) |
| **Review Date** | 2026-12-31 |

*Status key: `✅` Yes · `⚠️` Partial · `❌` No*

---

## 0. Opening & Framing

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 0.1 | Headline states customer benefit, not internal project name | ✅ | Title explicitly states the fan outcome: connecting with Cricket & Football fans, following clubs, and sharing victory stats. |
| 0.2 | First paragraph names customer, problem, and transformation | ✅ | Hypothesis identifies Cricket & Football fans, matchday engagement goals, and target retention/participation metrics. |
| 0.3 | Free of hype ("revolutionary", "game-changing", "next-gen") | ✅ | Crisp, plain consumer-product language; zero jargon or buzzwords. |
| 0.4 | Customer perspective throughout | ✅ | Problem, flows, and stories center on fans and club admins rather than backend plumbing. |

## 1. Problem & Customer

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 1.1 | Problem validated with real customer data/research | ❌ | Zero primary fan or club-admin interviews (`n = 0`). Honestly flagged with `[NEED: ...]` rather than fabricated. |
| 1.2 | Pure pain statement (no embedded solution) | ✅ | Captures fragmentation across score apps, noisy social feeds, and ephemeral chat walls. |
| 1.3 | Quantified negative impact | ⚠️ | Behavioral pain is clear, but time wasted or drop-off rates on competing apps are not yet quantified. |
| 1.4 | Persona distinguishes end-user fans vs. club admins | ⚠️ | Both are named in Section 2; user stories emphasize fans more heavily than club-admin workflows (e.g., pinning/moderating posts). |
| 1.5 | Urgency / why now | ⚠️ | Explains why Cricket + Football are strong launch sports, but lacks a crisp timing trigger (e.g., upcoming tournament calendar). |
| 1.6 | Existing alternatives evaluated | ⚠️ | Summarizes live-score apps, social feeds, and chat servers qualitatively; detailed competitor matrix lives on sibling branch `docs/arenaclub-data-and-market`. |
| 1.7 | Moat defined | ✅ | Club-level social graph, persistent structured victory-stat posts, and license-clean multi-sport ingestion. |
| 1.8 | Differentiated from generic social apps / chatbots | ✅ | Deterministic club feed + structured stats, zero doom-scroll or per-refresh LLM cost. |
| 1.9 | Validated demand signal (waitlist, pilot clubs, quotes) | ❌ | Pre-validation; no confirmed pilot fan clubs or waitlist commitments yet. |

## 2. Solution & Experience Design

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 2.1 | Crisp core value proposition | ✅ | Clear 1-sentence hypothesis and concise ASCII flow linked to full Mermaid diagrams in `docs/ARCHITECTURE.md`. |
| 2.2 | Addresses every raised pain point | ✅ | Solves fragmentation via dedicated clubs, structured victory cards, and blended matchday feeds. |
| 2.3 | Benefit language vs. architecture dump | ✅ | Keeps infra detail minimal in PRD and delegates diagrams/guardrails to `docs/ARCHITECTURE.md`. |
| 2.4 | Visual user flow (`input -> processing -> output`) | ✅ | Included in Section 5 and expanded with 3 Mermaid diagrams in `docs/ARCHITECTURE.md`. |
| 2.5 | Core requirements in user-story format | ✅ | Four crisp stories covering fans, contributors, returning users, and operators. |
| 2.6 | Simpler v1 choices justified over heavy tech | ✅ | Explicitly defers video streaming, live chat, betting, and GPU/LLM ranking. |
| 2.7 | Failure modes & edge cases addressed | ✅ | 15 concrete UX/API behavior cases cover caps, FIFO eviction, 404 likes, cold-start fallback, blank IDs, and malformed index fail-fast. |

## 3. Metrics & Success

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 3.1 | North Star metric defined | ✅ | D7 retention (`>= 30%`) for Cricket + Football beta cohort. |
| 3.2 | Customer-recognized primary metric | ✅ | Weekly active contributors (post, like, or poll vote) `>= 15%`. |
| 3.3 | Every primary metric has baseline AND SMART target | ⚠️ | Targets are SMART and time-bound; baselines are honestly marked `[NEED: ...]` until beta launches. |
| 3.4 | Leading & lagging indicators | ✅ | Day-1 clubs followed (leading) paired with D7 retention (lagging). |
| 3.5 | Secondary metrics included | ✅ | Cold-start feed non-empty rate (`100%`). |
| 3.6 | Anti-metrics / guardrails stated | ✅ | p95 latency `< 50 ms`, memory `< 180Mi`, `5xx < 0.1%`, unresolved spam/report guardrail. |
| 3.7 | Launch criteria defined | ⚠️ | Phase gates exist, though quantitative go/no-go thresholds for moving from Phase 1 to Phase 2 should be tightened. |
| 3.8 | Metric ownership & tracking method | ❌ | No analytics tool specified yet (e.g., Firebase Analytics / OpenTelemetry / structured event log) or metric owner named. |

## 4. Prioritization & Roadmap

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 4.1 | Components broken down with risk | ⚠️ | Phases are sequential, but durability (in-memory store), moderation, and Android package rename risks should carry explicit owner dates. |
| 4.2 | Data feasibility & licensing verified | ⚠️ | Strategy commits to open datasets and trademark-free synthetic fixtures; exact commercial license clearance is tracked separately on `docs/arenaclub-data-and-market`. |
| 4.3 | MVP narrowed with rationale | ✅ | Strong Non-Goals placed early in Section 4 (no video, no wagering, no extra sports in v1). |
| 4.4 | Phased roadmap (`Phase 0 -> 2`) | ✅ | Cleanly sequences prototype, closed alpha, and open-data matchday pilot. |
| 4.5 | Linked back to risks | ✅ | Defers public launch until persistence, moderation, and legal attribution gates pass. |

## 5. Ranking & Feed Strategy

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 5.1 | Offline & online evaluation plan | ⚠️ | Deterministic feed behavior is well-specified; offline ranking benchmark (e.g., `Recall@10` / `NDCG@10` vs. popularity) is still absent from v1 metrics. |
| 5.2 | Accuracy / relevance vs. baseline | ⚠️ | Cold-start popular fallback is defined, but no target lift over chronological/popularity baseline is set. |
| 5.3 | Prompting strategy | N/A | Non-LLM deterministic feed blending in v1. |
| 5.4 | Feedback iteration loop | ⚠️ | Likes and follows feed back into home ranking, but poll voting API contracts and comment threads are not yet specified in the 15 cases. |

## 6. Responsible Product, Safety & Legal

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 6.1 | Trust & safety / UGC moderation | ❌ | Open Question #2 flags reporting, profanity filtering, and rate limiting, but no concrete v1 moderation workflow or admin delete endpoint exists yet. |
| 6.2 | Fallback paths & reliability | ✅ | Cold-start fallback, bounded FIFO storage, fail-fast index loading, and immutable rollback documented. |
| 6.3 | Trademark, copyright & PII hygiene | ✅ | Excludes scraped scoreboards, copyrighted logos, and non-commercial datasets; requires attribution for open data. |

## 7. Business Case & Sustainability

| # | Check | Status | Notes |
| --- | --- | :---: | --- |
| 7.1 | Hosting & ongoing infra cost breakdown | ❌ | No monthly cost estimate yet (single container + DB + Firebase Auth/Firestore + Android distribution). |
| 7.2 | Monetization model / revenue hypothesis | ❌ | No explicit consumer monetization hypothesis yet (e.g., cosmetic club badges, sponsor matchday cards, or free community growth first). |
| 7.3 | Feature value vs. engineering cost tradeoff | ✅ | Choosing structured stat cards over video streaming and live chat keeps early infra costs minimal. |
| 7.4 | Directional go-to-market recommendation | ⚠️ | Names 2–3 fan-club matchday pilots, but acquisition channel details (e.g., campus/local club seeding, matchday sharing links) are missing. |

---

## Overall Verdict

| | |
| --- | --- |
| **Rating** | **Needs Work** *(strong product clarity, non-goals, and UX/API spec; unvalidated demand, missing moderation design, and no cost/monetization model)* |
| **Top Strengths** | 1. Crisp consumer identity (**ArenaClub**, Cricket + Football first) with disciplined Non-Goals protecting v1 scope.<br>2. Concrete 15-case UX/API behavior matrix covering bounded memory, FIFO eviction, cold-start fallback, and observability.<br>3. Honest flagging of `[NEED: ...]` baselines, synthetic-first CI hygiene, and trademark/open-data caution. |
| **Top Gaps** | 1. **Zero primary fan interviews (`n = 0`) and zero pilot clubs** — interview 12–15 Cricket/Football fans before investing in heavy backend features.<br>2. **No concrete UGC moderation / poll API spec** — define reporting, rate limits, club-admin removal, and poll schema before any closed alpha.<br>3. **No persistence, telemetry, or cost plan** — in-memory 5,000-post storage is great for prototype verification but cannot survive container restarts in Phase 1; add analytics ownership and monthly unit-cost estimates. |
| **Next Step** | Complete `docs/arenaclub-data-and-market` merge, run 12–15 fan/admin interviews, confirm persistence + moderation design, and tighten Phase 1 go/no-go thresholds before opening closed alpha. |
