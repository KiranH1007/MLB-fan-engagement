# Architecture Overview

## High-Level Design

```mermaid
flowchart LR
    Client["Android Client<br/>(Kotlin / Jetpack Compose)"] -->|"Firebase Auth & Firestore"| Firebase["Firebase"]
    Client -->|"HTTPS GET/POST<br/>5s timeout, 1 MiB cap"| API["Recommendation API<br/>(FastAPI / Uvicorn)"]
    Pipeline["Offline Pipeline<br/>(data_pipeline.py)"] -->|"Safe JSON artifact"| Index["RecommendationIndex<br/>(In-Memory + LRU Cache)"]
    API --> Index
```

## Components

1. **Android Client (`apps/android/`)**
   - Package `com.mlbfanconnect.app`, Material 3 + Jetpack Compose UI.
   - Authenticates via Firebase Auth and reads profile metadata from Firestore without hardcoded fallback user IDs.
   - Calls `BuildConfig.RECOMMENDATION_API_URL` with 5s connect/read timeouts, URL-encoded query parameters, and a 1 MiB response ceiling.
2. **Recommendation Service (`services/recommendation-api/`)**
   - Stateless FastAPI service running inside a slim, non-root `python:3.14-slim` container.
   - Loads a validated, immutable JSON `RecommendationIndex` once at startup and serves deterministic popularity-ranked results via `lru_cache(maxsize=1024)`.
   - Exposes `/v1/recommendations` (`GET` and `POST`), legacy `/` compatibility (`user_id`/`userid`), `/healthz`, and `/readyz`.
3. **Offline Data Pipeline (`data_pipeline.py`)**
   - Streams interaction records in a single O(n) pass into compact JSON artifacts (`user_players`, `player_content`, `popular_content`).
4. **Local Container Runtime (`Dockerfile` & `docker-compose.yml`)**
   - Multi-stage `python:3.14-slim` image running as non-root UID `10001` with `read_only: true`, dropped capabilities, `256m` memory limit, and `/healthz` healthcheck.
   - Deployable directly to any container platform (Cloud Run, Fly.io, Render, Railway, ECS, or a single VM) without maintaining Kubernetes manifests until multi-service orchestration is actually needed.

## Key Design Decisions

- **FastAPI + JSON instead of Cloud Function + `pickle.load`:** Eliminates arbitrary code execution risk, loads the index once at startup instead of per request, and caches deterministic top-N results with bounded memory.
- **No Kubernetes manifests in-repo:** A single stateless API with an in-memory JSON index does not justify maintaining 7 K8s manifests, HPA, PDB, and NetworkPolicies. Add orchestration config only when deploying to a real cluster.
- **Synthetic/open-data only:** No restricted third-party datasets or copyrighted logos are bundled. Local demos use `scripts/generate_sample_data.py`; production should plug in first-party events, permissively licensed datasets, or commercially licensed feeds.
- **Deferred Android Gradle/Compose upgrade:** Upgrading `apps/android/` to AGP 9.x / Kotlin 2.2+ is intentionally deferred until a JDK and `google-services.json` are available to verify builds in CI.

## Security & Performance Guardrails

- **Observability by default:** `X-Request-ID` propagation and `X-Response-Time-Ms` response timing headers.
- **Bounded memory & latency:** Hard caps on response payload size, request `limit`, LRU cache size, and container memory.
- **No secrets in git:** `google-services.json` and `.env*` files are strictly ignored.
