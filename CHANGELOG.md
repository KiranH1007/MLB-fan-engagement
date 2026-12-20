# Changelog

All notable changes to **MLB Fan Connect** are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Open-source FastAPI recommendation service (`services/recommendation-api/`) with startup-loaded JSON index, deterministic popularity ranking, LRU caching, `/healthz`, `/readyz`, `/v1/recommendations`, and unit/ASGI tests.
- Multi-stage non-root `Dockerfile`, `docker-compose.yml`, and hardened Kubernetes manifests (`infra/k8s/`) with HPA and PDB.
- GitHub enterprise governance files: CI workflow, Dependabot, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.editorconfig`, and `Makefile`.
- Architecture guide (`docs/ARCHITECTURE.md`) and ADR 001 (`docs/ADRs/001-monorepo-and-recommendation-service.md`).

### Changed
- Restructured repository into standard monorepo layout (`apps/android/`, `services/recommendation-api/`, `notebooks/`, `infra/k8s/`, `docs/`).
- Renamed Android project, package, theme, and resources uniformly to **MLB Fan Connect** (`com.mlbfanconnect.app`, `MlbFanConnectTheme`, `LoginActivity`).
- Externalized `RECOMMENDATION_API_URL` via Gradle `BuildConfig`, enforced 5s HTTP timeouts and 1 MiB response limit, and disabled cleartext traffic in `AndroidManifest.xml`.
- Renamed `LICENSE.md` to `LICENSE` and moved stray `mlb-logo-0.png` to `docs/assets/mlb-fan-connect-logo.png`.

### Removed
- Untracked committed `.idea/` IDE configuration files and removed dead commented-out code in `MainScreen.kt`.
- Removed hardcoded fallback Firebase UID (`6BQHSRCYU54WTOX`) and deprecated `support-annotations` dependency.

### Security
- Eliminated `pickle.load` pattern from recommendation serving in favor of validated JSON index loading.

## [1.0.0] - 2025-02-05

- Initial prototype release of MLB Fan Connect Android app and Colab content recommendation notebook.
