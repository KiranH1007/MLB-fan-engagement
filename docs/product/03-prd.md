# ArenaClub v1 — Connect With Cricket & Football Fans, Follow Clubs, and Share Victory Stats

**Author:** Kiran Hiremath  
**Date:** 2026-12-31  
**Status:** Draft — Stage 2/4 (Planning & Solution Review)

---

## 1. Hypothesis

We believe giving **Cricket and Football fans** a dedicated mobile-first fan-club app where they can follow athletes and clubs, share structured victory stats and match moments, and see a clean matchday home feed will earn repeat matchday habit — reaching **`>= 30%` D7 retention** and **`>= 15%` weekly post/reaction participation** among active club members within 60 days of beta launch.

---

## 2. Problem

- **Who:** Passionate Cricket and Football fans (ages 18–35, mobile-first) plus volunteer fan-club admins who organize matchday discussions and celebrate team/player milestones.
- **Pain:** Matchday fandom is fragmented across noisy tools built for other purposes:
  - *Live-score apps* excel at ball-by-ball or minute-by-minute numbers but lack persistent fan clubs, personal athlete follows, and fan-generated victory-stat sharing.
  - *General social feeds* bury match moments beneath algorithmic rage-bait, unrelated content, and unverified screenshots.
  - *Chat servers and forums* turn big wins into fast-scrolling message walls where structured stats and standout moments disappear within minutes.
- **Evidence status:** `[NEED: 12–15 primary interviews with Cricket and Football fans and club admins — see 02-user-research.md update on sibling branch docs/arenaclub-data-and-market]`.
- **Cost of inaction:** Fans default to scattered group chats during live matches; clubs lose a lasting record of community wins, rivalries, and top moments between fixtures.

---

## 3. Strategic Fit

- **Why Cricket + Football first:** Both sports combine massive mobile-first global audiences, frequent fixture calendars, passionate club/national loyalties, and stat-rich match moments (innings, strike rates, wickets, xG, goals, assists, clean sheets) that translate cleanly into shareable victory cards.
- **Moat (over time):** Not generic live scores — the moat is **(a)** club-level social graphs linking fans, athletes, and verified match moments, **(b)** structured victory-stat posts that stay searchable and shareable beyond matchday chat noise, and **(c)** multi-sport extensibility built on a license-clean open-data ingestion layer.
- **Differentiation vs. scoreboards and generic social apps:** Purpose-built club identity and structured victory-stat sharing with fast, deterministic feed blending — zero algorithmic doom-scrolling, zero paywalled stat screenshots, and zero token cost per feed refresh.

---

## 4. Non-Goals (v1)

- **NOT** streaming live video highlights, audio commentary, or copyrighted broadcast clips.
- **NOT** launching sports beyond **Cricket and Football** in v1 (schema stays multi-sport ready; additional sports wait for post-PMF demand).
- **NOT** shipping real-money betting, fantasy wagering, crypto fan tokens, or ticket marketplaces.
- **NOT** scraping commercial sports websites, committing copyrighted team logos, or using non-commercial academic datasets.
- **NOT** deploying GPU/LLM content generators or complex real-time chat infrastructure in v1 — structured posts, likes, follows, polls, and deterministic home feeds come first.
- **NOT** building native iOS or web apps before validating Android + API retention with an initial beta cohort.

---

## 5. Solution (v1 Scope)

### User Flow

```text
Sign In (Firebase Auth)
        │
        ▼  [1] Select launch sports (Cricket / Football) + follow fan clubs & athletes
GET /v1/clubs?sport=cricket|football   &   POST /v1/clubs/{club_id}/follow
        │
        ▼  [2] Share matchday victory stat (headline + up to 10 scalar stats + tags)
POST /v1/posts   (bounded FIFO store, max 5,000 posts)   &   POST /v1/posts/{post_id}/like
        │
        ▼  [3] Refresh personalized home feed (followed clubs + recent stats + popular fallback)
GET /v1/feed?user_id=<id>&limit=<1..50>   (with X-Request-ID + X-Response-Time-Ms)
        │
        ▼
Android Client (apps/android) renders club moments, victory cards, and reactions
```

*(Note: Full Mermaid diagrams for fan journey, system ingestion, and post-to-feed sequence live in [`docs/ARCHITECTURE.md`](../ARCHITECTURE.md). Backend v1 fan-club routes are developed on `feat/arenaclub-core-api`.)*

### Core Requirements (User Stories)

1. **As a Cricket or Football fan**, I can filter fan clubs by sport, follow my favorite clubs and athletes, and immediately see their latest victory stats in my home feed.
2. **As a matchday contributor**, I can share a victory-stat post with a headline, sport, club, optional tags, and structured numeric/text stat lines (capped at 10 scalar entries) so my club celebrates cleanly without chat clutter.
3. **As a returning fan**, I can like standout moments, discover popular posts when I follow few clubs (cold start), and experience fast, predictable feed loads with deterministic ordering.
4. **As an operator**, I can run the entire ArenaClub backend in a single hardened container (`docker compose up`) with health/readiness probes, bounded memory, and correlation IDs on every request.

### UX & API Behavior Specification (15 Concrete Cases)

| # | Action / Request | Expected UX / API Behavior |
| --- | --- | --- |
| 1 | `GET /v1/clubs?sport=cricket` | `200 OK`; returns only Cricket fan clubs with follower counts; unknown sport value rejected with `400`/`422`. |
| 2 | `GET /v1/clubs/{club_id}/posts?limit=20` | `200 OK`; returns newest-first victory-stat posts for that club; `limit` strictly capped at `<= 50` (`422` if `> 50`). |
| 3 | `POST /v1/posts` with valid `author_id`, `club_id`, `sport`, `headline`, and 4 scalar `stats` | `200`/`201`; creates post, returns assigned `post_id` and timestamp; post appears immediately in club feed. |
| 4 | `POST /v1/posts` with 11+ entries or nested objects inside `stats` | Rejected with `400`/`422`; keeps cards scannable and server payloads bounded. |
| 5 | `POST /v1/posts` when in-memory store already holds 5,000 posts | Oldest post is evicted FIFO before inserting the new post; memory stays strictly bounded. |
| 6 | `POST /v1/posts/{post_id}/like` for an existing post | `200 OK`; increments `like_count` atomically by 1 and returns updated count. |
| 7 | `POST /v1/posts/{post_id}/like` for a nonexistent `post_id` | `404 Not Found`; UI shows inline error toast and does not optimistically corrupt count. |
| 8 | `POST /v1/clubs/{club_id}/follow` for `user_id` | `200 OK`; records follow, increments club follower count (idempotent per user), and updates user's `/v1/feed` immediately. |
| 9 | `GET /v1/feed?user_id=<followed_fan>&limit=20` | `200 OK`; blends posts from followed clubs/athletes, recent victory stats, and popular fallback in deterministic order. |
| 10 | `GET /v1/feed?user_id=new_fan&limit=10` (zero follows) | `200 OK`; graceful cold-start fallback returns globally popular moments instead of an empty screen. |
| 11 | `GET /v1/recommendations?user_id=demo_user&limit=3` | `200 OK`; returns top 3 ranked items with `source: "personalized"` (or `"popular_fallback"` for unknown users). |
| 12 | `GET /v1/recommendations?user_id=   &limit=3` (blank/whitespace ID) | `400 Bad Request`; explicit error message; missing `user_id` also returns `400`. |
| 13 | Caller sends `X-Request-ID` of 500 chars (or omits it) | Overlong ID discarded; response echoes valid caller ID (`<= 64` chars) or generates 32-char UUID4 hex plus `X-Response-Time-Ms`. |
| 14 | Duplicate interaction rows in ETL JSONL input, or malformed JSON index at startup | ETL deduplicates cleanly via sets; malformed index fails fast with `ValueError` so corrupt data is never served. |
| 15 | `GET /healthz`, `GET /readyz`, and legacy `GET /?userid=demo_user&limit=1` | `/healthz` returns `200 OK`; `/readyz` returns `503` until index is loaded; legacy `/` returns backward-compatible payload. |

*(Data license note: Synthetic, trademark-free fixtures power local dev and CI via `scripts/generate_sample_data.py`. Real Cricket/Football event schemas — Cricsheet, OpenFootball, StatsBomb Open Data, Wikidata — and their commercial attribution rules are documented in `docs/DATA_SOURCES.md` on the sibling branch `docs/arenaclub-data-and-market`.)*

---

## 6. Success Metrics

| Metric | Type | Baseline | Target | Timeframe |
| --- | --- | --- | --- | --- |
| D7 retention (Cricket + Football beta users) | North Star | `[NEED: beta cohort baseline]` | `>= 30%` | 60 days post-beta |
| Weekly active contributors (post or like/poll vote) | Primary | `[NEED: beta cohort baseline]` | `>= 15%` of WAU | 60 days post-beta |
| Clubs followed per activated fan (Session 1) | Leading | `[NEED: onboarding funnel]` | `>= 2` clubs | Day 1 |
| Cold-start feed non-empty rate | Quality | `[NEED: automated test check]` | `100%` (when catalog non-empty) | v1 launch |
| Feed API latency (p95) | Guardrail | `[NEED: load test]` | `< 50 ms` | Continuous |
| Container memory footprint | Guardrail | `256Mi` container limit | `< 180Mi` steady-state | Continuous |
| Error rate (`5xx`) | Guardrail | `0%` | `< 0.1%` | Continuous |
| Report / spam incident rate per 1,000 posts | Safety Guardrail | `[NEED: moderation policy]` | `< 2` unresolved > 24h | Post-beta |

---

## 7. Rollout Plan

1. **Phase 0 (Current — Prototype Foundation):** Harden container runtime, finalize Architecture/PRD docs, ship trademark-free Cricket + Football sample data and v1 in-memory fan-club API (`feat/arenaclub-core-api`).
2. **Phase 1 (Closed Alpha — 50–100 Cricket & Football fans):** Connect Android app (`apps/android/`) to deployed API, add persistent storage (Postgres or Firestore) + basic post reporting/moderation, and measure D1/D7 retention and post creation rate.
3. **Phase 2 (Open-Data Live Matchday Pilot):** Integrate license-cleared Cricket + Football schedules and stats (Cricsheet, OpenFootball, Wikidata; StatsBomb with attribution), run 2–3 fan-club matchday pilots, and verify hosting unit economics.
4. **Rollback:** Revert container image tag to prior immutable SemVer release; `REC_API_ALLOW_SAMPLE_DATA=false` and `/readyz` gate prevent broken artifacts from accepting traffic.

---

## 8. Open Questions

| # | Question | Owner | Target |
| --- | --- | --- | --- |
| 1 | `[NEED: interview data]` Do Cricket and Football fans want structured victory-stat templates (e.g., player-of-the-match cards) more than freeform text posts? | Founder / PM | +2 weeks |
| 2 | `[NEED: moderation design]` What lightweight reporting, profanity filtering, and rate-limiting rules launch before public user-generated posts? | Eng / Trust & Safety | Before Phase 1 |
| 3 | `[NEED: brand & Firebase]` Confirm final Android package rename (`com.mlbfanconnect.app` → `com.arenaclub.app`) and re-register Firebase project. | Founder / Eng | Next sprint |
| 4 | `[NEED: persistence choice]` Select Postgres vs. Firestore for durable posts, follows, polls, and likes beyond the 5,000-post in-memory v1 store. | Eng | Phase 1 |
| 5 | `[NEED: legal check]` Verify exact StatsBomb Open Data attribution placement and ensure zero real-world club/athlete trademark misuse prior to public launch. | Founder | Before Phase 2 |
