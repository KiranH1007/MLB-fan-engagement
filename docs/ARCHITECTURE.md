# Architecture Overview

## High-Level Design

```mermaid
flowchart LR
    Client["Android Client<br/>(Kotlin / Jetpack Compose)"] -->|"Firebase Auth & Firestore"| Firebase["Firebase"]
    Client -->|"HTTPS GET/POST<br/>5s timeout, bounded body"| API["Recommendation API<br/>(FastAPI / Uvicorn)"]
    Pipeline["Offline Pipeline<br/>(data_pipeline.py)"] -->|"Safe JSON artifact"| Index["RecommendationIndex<br/>(In-Memory + LRU Cache)"]
    API --> Index
    API -->|"Probes: /healthz, /readyz"| K8s["Kubernetes<br/>(HPA + PDB)"]
```

## Components

1. **Android Client (`apps/android/`)**
   - Package `com.mlbfanconnect.app`, Material 3 + Jetpack Compose UI.
   - Authenticates via Firebase Auth and loads profile metadata from Firestore without hardcoded fallback user IDs.
   - Calls `BuildConfig.RECOMMENDATION_API_URL` with 5s connect/read timeouts, URL-encoded query parameters, and a 1 MiB response ceiling.
2. **Recommendation Service (`services/recommendation-api/`)**
   - Replaces the legacy Cloud Function (`pickle.load` per request) with a stateless FastAPI service.
   - Loads a validated, immutable JSON `RecommendationIndex` once at startup and serves deterministic popularity-ranked results via `lru_cache(maxsize=1024)`.
   - Exposes `/v1/recommendations` (`GET` and `POST`), legacy `/` compatibility (`user_id`/`userid`), `/healthz`, and `/readyz`.
3. **Offline Data Pipeline (`data_pipeline.py`)**
   - Streams interaction records in a single O(n) pass into compact JSON artifacts (`user_players`, `player_content`, `popular_content`).
4. **Infrastructure (`infra/k8s/` & `Dockerfile`)**
   - Multi-stage `python:3.14-slim` container with `PYTHONUTF8=1`, BuildKit pip cache mount, and non-root UID `10001`.
   - Namespace `mlb-fan-connect` enforces Pod Security Admission (`restricted`) alongside a default-deny `NetworkPolicy` (ingress TCP `8080`, egress DNS `53`).
   - Kubernetes Deployment with `readOnlyRootFilesystem: true`, dropped capabilities, pinned SemVer image tag, resource requests/limits, HPA (`2–8` replicas), and PDB (`minAvailable: 1`).

## Security & Performance Guardrails

- **No unsafe deserialization:** JSON artifacts replace Python `pickle`.
- **Observability by default:** `X-Request-ID` propagation and `X-Response-Time-Ms` response timing headers.
- **Bounded memory & latency:** Hard caps on response payload size, request `limit`, LRU cache size, and container memory.
- **No secrets in git:** `google-services.json` and `.env*` files are strictly ignored.
