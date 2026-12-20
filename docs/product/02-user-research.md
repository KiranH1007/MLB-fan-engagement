# User Research: Plan & Synthesis Template

**Status:** Discovery — Pre-Interview (`n = 0` interviews conducted yet)  
**Research Question:** *How do product and engineering teams behind 10K–500K MAU content/fan apps currently personalize feeds, where do existing tools break down, and what would trigger them to adopt or pay for PulseFeed?*  
**Date:** 2026-12-20

> **Integrity note:** No user interviews have been run yet. This document records **zero fabricated quotes or findings**. Fill the synthesis tables below directly from recorded transcripts and mark confidence honestly (`High` / `Medium` / `Low`).

---

## Target Participant Cohorts

| Segment | Target `n` | Role (User vs. Buyer) | Qualification Criteria |
| --- | :---: | --- | --- |
| **A. App Engineering Leads** | 5–6 | Technical evaluator / integrator | Building a mobile/web content or community feed (10K–500K MAU) |
| **B. Product Managers / Growth Leads** | 4–5 | Economic buyer / owner of retention | Owns D7/D30 retention, CTR, or session depth; evaluating or using SaaS recommenders |
| **C. Independent / Agency Builders** | 3–4 | Fast-adopter champion | Shipping multiple white-label media, creator, or sports/event apps |

---

## 10-Question Discovery Script (Behavior Over Opinion)

1. *Walk me through the last time you changed how items are ordered in your home feed.*
2. *What signals are you currently collecting from users (views, likes, saves, follows), and where are they stored?*
3. *Have you evaluated Algolia Recommend, Recombee, AWS Personalize, or Gorse? What happened?*
4. *How long does it take today from launching a new post/video to it appearing in the right user's feed?*
5. *What broke the last time traffic spiked (live event, viral drop, push notification)?*
6. *How do you currently measure whether feed changes actually helped retention or CTR?*
7. *What stops you from adopting a third-party recommendation API tomorrow (cost, latency, privacy, vendor lock-in, engineering effort)?*
8. *How much are you spending today (dollars + engineering hours/month) on feed ranking or search?*
9. *If you dropped in a single Docker container tomorrow, what exact endpoint/schema would make integration painless?*
10. *What would make you rip out a recommendation tool 60 days after installing it?*

---

## Key Findings (To Be Populated Post-Interviews)

*Use verbatim quotes only. Label findings from 1–2 participants as **signals**, not conclusions. Distinguish **what users did** from **what they said**.*

| # | Finding (1 sentence) | Evidence (`n/N`, verbatim quote) | Confidence | Product Implication |
| --- | --- | --- | :---: | --- |
| 1 | `[NEED: interview data]` | — | Low | — |
| 2 | `[NEED: interview data]` | — | Low | — |
| 3 | `[NEED: interview data]` | — | Low | — |

## Themes

| Theme | Frequency | Representative Quote | Implication |
| --- | :---: | --- | --- |
| Onboarding / integration friction | `[NEED: data]` | — | — |
| Pricing cliffs & cloud bills | `[NEED: data]` | — | — |
| Trust / offline eval visibility | `[NEED: data]` | — | — |
| Data privacy / self-hosting | `[NEED: data]` | — | — |

## Unvalidated Hypotheses to Test (Surprises Watchlist)

1. **H1:** Teams abandon SaaS recommenders primarily because of opaque billing spikes during live-event traffic surges.
2. **H2:** Teams prefer a single stateless container over multi-service OSS stacks (Redis + worker + DB) even if max throughput is lower.
3. **H3:** Engineering leads will reject any recommender that cannot show reproducible offline metrics (`NDCG@10` / `Recall@10`) against a popularity baseline.
4. **H4:** Cold-start item matching matters more in the first 30 days than collaborative filtering because new apps have sparse interaction graphs.

## Current Gaps

- Zero primary interviews conducted across Segments A, B, or C.
- Willingness-to-pay thresholds ($199 vs. $499 vs. $999/mo) are unvalidated market proxies only.
- Mobile SDK vs. REST-only integration preference is unknown.

## Immediate Next Actions

1. Recruit 10–12 participants via GitHub communities, Indie Hackers, r/mlops, and LinkedIn app leads.
2. Run 25-minute structured interviews; log verbatim quotes and exact current-spend numbers.
3. Update this file and replace `[NEED: interview data]` markers in [`03-prd.md`](03-prd.md) before locking v1.1 scope.
