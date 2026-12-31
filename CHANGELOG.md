# Changelog

All notable changes to **ZingSquad** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.0.0] - 2026-12-31

Major rebrand and product pivot from the legacy MLB Fan Connect hackathon prototype (`v1.0.0`) to **ZingSquad** — an independent, multi-sport (**Cricket & Football**) fan engagement app centered on Private Squad Rooms, phase-locked Match Polls, shareable Flex Cards, 24h Match Stories, and anti-gaming Zing Coins rewards.

### Added
- **Private Squad & Creator Rooms** (`poll_store.py`, `main.py`, `web_ui.py`): SQLite-backed rooms with 6-character invite codes, `?squad=CODE` auto-join links, seeded demo rooms (`CRK101`, `BBL202`, `FTB303`), and shareable **Flex Cards** (`/v1/squads/{room_id}/receipt`).
- **Phase-Locked Match Polls** (`poll_store.py`): SQLite WAL storage for `matches`, `polls`, `poll_votes`, and durable `user_vote_ledger` supporting `pre_match` (locks at toss/kickoff), `break` (innings break / halftime), and `post_match` verdict polls, plus automatic 24h TTL purge of raw vote records.
- **Fan Clubs, Victory-Stat Posts & Feed API** (`club_store.py`, `main.py`): Bounded thread-safe clubs/posts store with follow & unfollow (`POST/DELETE /v1/clubs/{id}/follow`), toggleable likes, deduplicated non-author views, comments, preferred-sport auto-filtering, and validated media fields (`image`/`video_link`, `http(s)` only, `<= 120s` clip cap).
- **24h Match Stories** (`engagement_store.py`): Gold-ring expiring stories (`GET/POST /v1/stories`) with toggleable reactions (`POST /v1/stories/{id}/react`).
- **Zing Coins Anti-Gaming Rewards & Profile Wallet** (`engagement_store.py`, `web_ui.py`): Square-root view curve (`floor(10 * sqrt(unique_views))`), capped per-post like coins, merch reward tiers (`250`, `1000`, `2500`), Profile wallet view, and Leaderboard.
- **Interactive Web Preview UI** (`web_ui.py`): Warm alabaster (`#FAF9F6`), obsidian (`#141413`), and champagne gold (`#C9971F`) SPA served at `/` (for browsers) and `/app`, with inline feed composer and progressive `New Post` modal drawers.
- **FastAPI Recommendation Service & Streaming ETL** (`services/recommendation-api/`): Startup-loaded JSON index, deterministic ranking, LRU cache, `X-Request-ID` & `X-Response-Time-Ms` middleware, `/healthz`, `/readyz`, `/v1/recommendations`, `python -m recommendation_api.data_pipeline` CLI, synthetic open-data generator (`scripts/generate_sample_data.py`), and 17 unit/ASGI tests.
- **Android Integration & Original Brand Assets**: `ZingSquadApiClient.kt` (5s timeout, 1 MiB response cap, club follow/unfollow), debug-only `network_security_config.xml`, obsidian/gold lightning-Z adaptive icons, and `docs/assets/app-icon.jpg`.
- **Product Discovery & Repository Governance**: `docs/product/` (`01-market-research.md`, `02-user-research.md`, `03-prd.md`, `04-prd-review.md`), `docs/ARCHITECTURE.md` (with Mermaid diagrams), `docs/DATA_SOURCES.md`, multi-stage non-root `Dockerfile`, `docker-compose.yml`, CI workflow, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.editorconfig`, and `Makefile`.

### Changed
- **BREAKING:** Rebranded product, Android package (`com.zingsquad.app`), SQLite database (`artifacts/zingsquad.db`), rewards (**Zing Coins**), logo, and documentation to **ZingSquad** (after retiring the colliding `ArenaClub` and earlier `PulseFeed` / `MLB Fan Connect` names).
- Switched default seeded sports and synthetic datasets to trademark-free **Cricket & Football** clubs and athletes; upgraded Dockerfile and CI target to **Python 3.14**.
- Restructured repository into standard monorepo layout (`apps/android/`, `services/recommendation-api/`, `docs/`).
- Renamed `Receipt` copy to **Flex Card**, replaced defensive `"zero betting"` UI copy with confident Gen-Z copy, and kept legal disclaimers internal to the PRD.
- Externalized `RECOMMENDATION_API_URL` via Gradle `BuildConfig` and kept `Zing Coins` inside **Profile** rather than cluttering the main feed/navbar.

### Fixed
- Kept tab label as **Match Polls** (while retaining `"call"` as the verb inside cards and Flex Card copy) for instant first-time clarity.
- Hid the `YouTube live stream URL (optional)` field in room creation unless **Creator Room** is selected, and skipped sending it for Friends Squads.
- Made post likes and story reactions toggleable (tick/untick) per `user_id` and removed parenthetical sport labels from club selectors.
- Fixed Windows uvicorn dev command (`--app-dir`) so imports never drop on startup.
- Added club unfollow support and restored the **Leaderboard** tab label.

### Removed
- Cut 1-over live timer polls, full ball-by-ball scorecards, heavy video transcoding, and generic Reels feed from MVP scope.
- Scrubbed restricted MLB hackathon dataset and legacy cloud project references; removed redundant `notebooks/`, unused `infra/k8s/`, `docs/ADRs/`, and `.github/dependabot.yml` (14 stale Dependabot branches and 8 legacy hackathon branches pruned).
- Untracked committed `.idea/` files, dead commented-out code in `MainScreen.kt`, hardcoded Firebase UID fallback, and deprecated `support-annotations` dependency.

### Security
- Eliminated `pickle.load` in recommendation serving in favor of validated JSON index loading.
- Disabled cleartext HTTP traffic in release `AndroidManifest.xml` (debug-only exception for `10.0.2.2:8080`), enforced strict `http(s)` media URL validation, and bounded all in-memory stores with FIFO/LRU caps.

## [1.0.0] - 2025-02-05

- Initial prototype release of MLB Fan Connect Android app and Colab content recommendation notebook.
