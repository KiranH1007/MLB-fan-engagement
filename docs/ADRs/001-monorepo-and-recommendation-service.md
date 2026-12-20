# ADR 001: Monorepo Standardization & Open-Source Recommendation Service

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

The repository originally used inconsistent naming (`MLB-fan-engagement`, `mlbfanengagementapp`, `fanengagementapp`, `com.example.fanengagementapp`, `MLB Fan Connect`), tracked IDE configuration files (`.idea/`), carried orphan prototype branches from early Colab notebooks, and kept recommendation serving logic commented inside a Jupyter notebook using `pickle.load` per HTTP request.

## Decision

1. **Standardize brand and package naming:**
   - Display name: **MLB Fan Connect**
   - Slug: `mlb-fan-connect`
   - Android package/applicationId: `com.mlbfanconnect.app`
   - Python service package: `recommendation_api` under `services/recommendation-api/`
2. **Adopt a clean monorepo layout:** `apps/android/`, `services/recommendation-api/`, `notebooks/`, `infra/k8s/`, `docs/`, and `.github/`.
3. **Replace legacy Cloud Function prototype with FastAPI + JSON artifacts:**
   - Eliminates arbitrary code execution risk from `pickle.load`.
   - Moves index loading to startup and caches deterministic top-N results with bounded LRU memory.
4. **Archive legacy orphan branches:** Tag tip `1b2db98` (`build-fan-engagement-application-using-ai-models`, which includes `load-data-using-pandas` and `set-up-google-cloud-and-github-authentication`) as `archive/legacy-colab-prototype` before pruning stale remote branches.

## Consequences

- **Positive:** Portable open-source deployment (Docker/K8s/any cloud), automated CI validation, faster O(k) recommendation serving, zero committed IDE noise, and uniform GitHub governance.
- **Action required:** Firebase project owners must register `com.mlbfanconnect.app` and supply a fresh `apps/android/app/google-services.json` before building signed Android releases.
