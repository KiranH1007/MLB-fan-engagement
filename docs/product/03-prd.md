# ZingSquad v1 — Private Squad Rooms, Match Calls & Shareable Receipts

**Author:** Kiran Hiremath  
**Date:** 2026-12-31  
**Status:** Accepted MVP Pivot — Free-to-Play (Zero Real-Money Betting)

---

## 1. Hypothesis

We believe giving Cricket and Football fans **1-link Private Squad Rooms** paired with **phase-locked Match Calls** (pre-match, innings break / halftime, post-match verdict) and **shareable Receipt cards** will outperform generic "live 1-over poll" apps on weekly return rate because fans already debate matches in WhatsApp groups and want verified bragging rights without switching away from live TV.

---

## 2. Strategic Positioning (Why ZingSquad Wins)

| Competitor | What They Own | ZingSquad Wedge |
| --- | --- | --- |
| **Hotstar / JioCinema** | Live video + 1-over polls (zero broadcast delay) | We never race TV latency — we own **Pre-Match**, **Halftime / Innings Break**, and **Post-Match** pauses where fans pick up their phone. |
| **Cricbuzz / FotMob** | Fast utility scoreboards | Scoreboards are commoditized. We own **squad identity, season-long call accuracy, and debate**. |
| **Instagram / Reddit** | Generic photos, clips, anonymous threads | No verified prediction history, no private WhatsApp-style squad leaderboard, no creator-hosted match rooms. |
| **Single-team apps (e.g. RCB)** | One franchise walled garden | Cross-club, cross-sport rival banter in one app — users don't install 12 team apps. |

**Zero real-money betting:** Predictions are **100% free-to-play**. No cash wagers, no odds, no cash payouts. Rewards (**Zing Coins**) fund brand-sponsored merch discounts and club badges — keeping ZingSquad clear of real-money gambling regulation in India and globally.

---

## 3. Core MVP Loop (v1)

1. **Private Squad & Creator Rooms (`GET/POST /v1/squads`, `POST /v1/squads/join`):** 1-tap 6-character invite code / `?squad=CODE` link for WhatsApp friend groups or **YouTube creators** (creators pin the link on live streams — YouTube delivers video, ZingSquad captures the interactive squad scoreboard!).
2. **Phase-Locked Match Calls (`GET /v1/polls`, `POST /v1/polls/{id}/vote`):**
   - **`pre_match`:** Locks at toss / kickoff.
   - **`break`:** Innings break / halftime (15–20 min phone-pickup window).
   - **`post_match`:** Final verdict & ratings. Raw `poll_votes` rows auto-purge **24 hours after match end** while compact summaries and **Zing Coins** persist in SQLite.
3. **Shareable Receipt Cards (`GET /v1/squads/{room_id}/receipt`):** Copy-ready bragging-rights card showing `@top_caller`, accuracy %, and invite code for WhatsApp/Instagram.
4. **Clean Creator Feed + 24h Stories:** Progressive 3-second composer (caption + optional 📷 photo/clip `≤ 2 min`, 🔗 link, 📊 stat), toggleable likes/reactions, and **Zing Coins** strictly inside **Profile** (anti-gaming `floor(10 × √unique_views)` curve).

---

## 4. Explicit Non-Goals (Cut / Deferred)

- **NO** 1-over live timer polls (broadcasters win that latency race).
- **NO** full ball-by-ball scorecards (Cricbuzz/FotMob already own it).
- **NO** heavy raw video transcoding / hosting infrastructure in v1.
- **NO** generic public Reels feed competing with Instagram.
- **NO** real-money betting, cash contests, or gambling odds.

---

## 5. Planned AI Integration (Next Dedicated Phase)

1. **CPU-fast feed & room ranking:** Hybrid TF-IDF + recency + squad affinity (zero LLM token cost per feed load).
2. **Auto-generated Receipt blurbs:** Punchy 1–2 line match recap cards turning crowd splits into shareable copy.
3. **Trust & safety (cloud phase):** Automated spam/toxicity moderation on comments and squad names once cloud credentials are wired.

---

## 6. Success Metrics & Open Questions

| Metric | Type | Baseline | Target | Timeframe |
| --- | --- | --- | --- | --- |
| Squad Rooms created via invite links | North Star | `0` | `50` active rooms (5+ members) | 60 days post-pilot |
| Pre-match / Break Call completion rate | Leading | `[NEED: pilot]` | `>= 45%` of room WAU | 30 days post-pilot |
| Receipt share tap rate | Viral K-factor | `[NEED: pilot]` | `>= 15%` of ended matches | 30 days post-pilot |
| `5xx` error rate / p95 API latency | Guardrail | `0%` / `<35ms` local | `<0.1%` / `<50ms` | Continuous |

- **Open:** `[NEED: 10–12 user interviews]` Validate willingness of 3–5 YouTube Cricket/Football creators to pin a ZingSquad room link during match streams.
- **Open:** `[NEED: cloud storage]` Wire signed S3/R2/GCS upload URLs before enabling public video uploads.
