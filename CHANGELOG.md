# Changelog

All notable changes to **MLB Fan Connect** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Original trademark-free adaptive Android launcher icon (`ic_launcher_background.xml`, `ic_launcher_foreground.xml`, `ic_launcher_round.xml`) and brand mark (`docs/assets/app-icon.jpg`).
- Synthetic event generator (`scripts/generate_sample_data.py`) for local end-to-end testing without restricted third-party data.
- ADR 003 (`docs/ADRs/003-open-data-and-brand-assets.md`) documenting removal of restricted hackathon references and open-data alternatives.
- Streaming CLI ETL entrypoint (`python -m recommendation_api.data_pipeline --input ... --output ...`) handling JSON arrays, single objects, and JSONL directories, plus Docker Compose healthcheck.
- `X-Request-ID` correlation propagation and `X-Response-Time-Ms` middleware in `services/recommendation-api/`.
- Kubernetes `namespace.yaml` enforcing Pod Security Admission (`restricted`) and default-deny `networkpolicy.yaml`.
- ADR 002 (`docs/ADRs/002-dec-2026-runtime-and-psa-restricted.md`) capturing Dec 2026 runtime upgrades and the deferred Android AGP 9.x migration path.
- Open-source FastAPI recommendation service (`services/recommendation-api/`) with startup-loaded JSON index, deterministic popularity ranking, LRU caching, `/healthz`, `/readyz`, `/v1/recommendations`, and unit/ASGI tests.
- Multi-stage non-root `Dockerfile`, `docker-compose.yml`, and hardened Kubernetes manifests (`infra/k8s/`) with HPA and PDB.
- GitHub enterprise governance files: CI workflow, Dependabot, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.editorconfig`, and `Makefile`.
- Architecture guide (`docs/ARCHITECTURE.md`) and ADR 001 (`docs/ADRs/001-monorepo-and-recommendation-service.md`).

### Changed
- Reframed `README.md` and `services/recommendation-api/` metadata as sport- and vertical-agnostic **Fan Engagement AI Middleware**.
- Rewrote `README.md` into a concise, buzzword-free engineering specification with architecture diagram, design guarantees, API reference, and synchronized links.
- Upgraded Dockerfile and CI Python runtime target to `3.14` (`python:3.14-slim`, `PYTHONUTF8=1`, BuildKit pip cache mount).
- Restructured repository into standard monorepo layout (`apps/android/`, `services/recommendation-api/`, `notebooks/`, `infra/k8s/`, `docs/`).
- Renamed Android project, package, theme, and resources uniformly to **MLB Fan Connect** (`com.mlbfanconnect.app`, `MlbFanConnectTheme`, `LoginActivity`).
- Externalized `RECOMMENDATION_API_URL` via Gradle `BuildConfig`, enforced 5s HTTP timeouts and 1 MiB response limit, and disabled cleartext traffic in `AndroidManifest.xml`.
- Renamed `LICENSE.md` to `LICENSE` and moved stray `mlb-logo-0.png` to `docs/assets/mlb-fan-connect-logo.png`.

### Removed
- `.github/dependabot.yml` (and pruned its 14 auto-generated branches) to keep repository branches clean; replaced with monthly grouped manual dependency maintenance policy in `CONTRIBUTING.md`.
- Untracked committed `.idea/` IDE configuration files and removed dead commented-out code in `MainScreen.kt`.
- Removed hardcoded fallback Firebase UID (`6BQHSRCYU54WTOX`) and deprecated `support-annotations` dependency.

### Security
- Eliminated `pickle.load` pattern from recommendation serving in favor of validated JSON index loading.

## [1.0.0] - 2025-02-05

- Initial prototype release of MLB Fan Connect Android app and Colab content recommendation notebook.
