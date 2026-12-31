# Changelog

All notable changes to **MLB Fan Connect** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Daily match-day habit loop (`engagement_store.py`): `GET/POST /v1/posts/{id}/comments`, `GET /v1/polls`, `POST /v1/polls/{id}/vote` (idempotent +10 XP), `GET /v1/leaderboard`, preferred-sport auto-filtering on `/v1/clubs`, and validated media fields (`image`/`video_link`, `https://` only, `<= 120s` clip cap).
- Android `ArenaClubApiClient.kt` wired to `/v1/clubs`, `/v1/feed`, `/v1/posts`, `/v1/posts/{id}/like`, and `/v1/clubs/{id}/follow` with 5s timeouts and 1 MiB response cap, plus debug-only `network_security_config.xml` for emulator `10.0.2.2:8080`.
- Product discovery pack under `docs/product/` (`01-market-research.md`, `02-user-research.md`, `03-prd.md`, `04-prd-review.md`).
- Original trademark-free adaptive Android launcher icon (`ic_launcher_background.xml`, `ic_launcher_foreground.xml`, `ic_launcher_round.xml`) and brand mark (`docs/assets/app-icon.jpg`).
- Synthetic event generator (`scripts/generate_sample_data.py`) for local end-to-end testing without restricted third-party data.
- Streaming CLI ETL entrypoint (`python -m recommendation_api.data_pipeline --input ... --output ...`) handling JSON arrays, single objects, and JSONL directories, plus Docker Compose healthcheck.
- `X-Request-ID` correlation propagation and `X-Response-Time-Ms` middleware in `services/recommendation-api/`.
- Open-source FastAPI recommendation service (`services/recommendation-api/`) with startup-loaded JSON index, deterministic popularity ranking, LRU caching, `/healthz`, `/readyz`, `/v1/recommendations`, and unit/ASGI tests.
- Multi-stage non-root `Dockerfile` and `docker-compose.yml` with read-only rootfs and resource limits.
- GitHub governance files: CI workflow, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.editorconfig`, and `Makefile`.
- Consolidated architecture guide and key design decisions in `docs/ARCHITECTURE.md`.

### Changed
- Pivoted MVP to **Private Squad Rooms, Phase-Locked Match Calls** (`pre_match` / `break` / `post_match`), **Shareable Receipt Cards**, and **free-to-play Zing Coins** — cut 1-over live timer polls, ball-by-ball scorecards, and real-money betting exposure.
- Rebranded product, Android package (`com.zingsquad.app`), SQLite DB (`zingsquad.db`), rewards (**Zing Coins**), branch (`feat/zingsquad-v1`), logo, and documentation to **ZingSquad** (replacing the colliding `ArenaClub` name).
- Standardized product naming to **PulseFeed** (Personalization & Feed Ranking API) across `README.md`, `docs/product/`, and `services/recommendation-api/`, replacing "middleware" jargon.
- Upgraded Dockerfile and CI Python runtime target to `3.14` (`python:3.14-slim`, `PYTHONUTF8=1`, BuildKit pip cache mount).
- Restructured repository into standard monorepo layout (`apps/android/`, `services/recommendation-api/`, `notebooks/`, `docs/`).
- Renamed Android project, package, theme, and resources uniformly to **MLB Fan Connect** (`com.mlbfanconnect.app`, `MlbFanConnectTheme`, `LoginActivity`).
- Externalized `RECOMMENDATION_API_URL` via Gradle `BuildConfig`, enforced 5s HTTP timeouts and 1 MiB response limit, and disabled cleartext traffic in `AndroidManifest.xml`.
- Renamed `LICENSE.md` to `LICENSE` and replaced stray logo with original asset (`docs/assets/app-icon.jpg`).

### Removed
- Redundant `notebooks/` directory (superseded by `scripts/generate_sample_data.py` and `data_pipeline.py`).
- Unused `infra/k8s/` placeholder manifests and redundant `docs/ADRs/` files (key design decisions folded into `docs/ARCHITECTURE.md`).
- `.github/dependabot.yml` (and pruned its 14 auto-generated branches) to keep repository branches clean; replaced with monthly grouped manual dependency maintenance policy in `CONTRIBUTING.md`.
- Untracked committed `.idea/` IDE configuration files and removed dead commented-out code in `MainScreen.kt`.
- Removed hardcoded fallback Firebase UID (`6BQHSRCYU54WTOX`) and deprecated `support-annotations` dependency.

### Security
- Eliminated `pickle.load` pattern from recommendation serving in favor of validated JSON index loading.

## [1.0.0] - 2025-02-05

- Initial prototype release of MLB Fan Connect Android app and Colab content recommendation notebook.
