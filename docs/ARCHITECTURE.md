# ArenaClub Architecture Overview

ArenaClub is a consumer multi-sport fan engagement platform launching with **Cricket and Football** first. Fans follow athletes and fan clubs, share structured victory stats and match moments, participate in polls and reactions, and browse a fast, deterministic home feed.

---

## 1. End-to-End Fan User Journey

```mermaid
flowchart TD
    Start["Launch ArenaClub"] --> Auth["Sign In (Firebase Auth)"]
    Auth --> Onboard["Pick Launch Sports (Cricket and Football)"]
    Onboard --> Clubs["Browse and Follow Fan Clubs"]
    Clubs --> Athletes["Follow Athletes in Each Club"]
    Athletes --> Feed["Open Personalized Home Feed"]
    Feed --> Choice{"Matchday Action"}
    Choice -->|"Share"| Post["Create Victory Stat Post (Headline, Stats, Tags)"]
    Choice -->|"React"| Like["Like Posts and Vote in Match Polls"]
    Choice -->|"Discover"| Explore["Switch Club Feeds or Filter by Sport"]
    Post --> Stored["Post Validated and Stored in Club Feed"]
    Like --> Stored
    Stored --> ReRank["Home Feed Re-Blends Followed and Recent Moments"]
    Explore --> Clubs
    ReRank --> Feed
```

---

## 2. System & Open-Data Ingestion Architecture

```mermaid
flowchart LR
    subgraph ClientTier ["Client Tier (apps/android)"]
        App["Kotlin and Jetpack Compose App"]
    end

    subgraph IdentityTier ["Identity and Profile"]
        FB["Firebase Auth and Firestore"]
    end

    subgraph OpenDataTier ["Open Sports Data Inputs"]
        CS["Cricsheet (Cricket Ball-by-Ball)"]
        OF["OpenFootball (Match Schedules and Scores)"]
        SB["StatsBomb Open Data (Football Events, Attribution)"]
        WD["Wikidata (CC0 Entities and Metadata)"]
        SYN["Synthetic Generator (scripts/generate_sample_data.py)"]
    end

    subgraph PipelineTier ["Offline Ingestion"]
        ETL["Streaming ETL (data_pipeline.py, O(n) Pass)"]
        JSON["Validated JSON Index Artifact"]
    end

    subgraph ServiceTier ["ArenaClub Backend (services/recommendation-api)"]
        API["FastAPI Service (Uvicorn, Non-Root UID 10001)"]
        IDX["In-Memory Index and LRU Cache (max 1024)"]
        FAN["Bounded Fan-Club and Post Store (FIFO max 5000)"]
    end

    App -->|"Auth Token and Profile"| FB
    App -->|"HTTPS GET and POST (5s timeout, 1 MiB cap)"| API
    CS --> ETL
    OF --> ETL
    SB --> ETL
    WD --> ETL
    SYN --> ETL
    ETL --> JSON
    JSON -->|"Loaded Once at Startup (No pickle)"| IDX
    API --> IDX
    API --> FAN
```

*Note on data sources:* Open-data adapters are planned behind the streaming ETL interface. Exact license terms, commercial-use rules, and field mappings are tracked in `docs/DATA_SOURCES.md` on the sibling branch `docs/arenaclub-data-and-market`. Local development and CI exclusively use synthetic, trademark-free events from `scripts/generate_sample_data.py`.

---

## 3. Sharing a Victory Stat Post & Updating Personalized Fan Feeds

```mermaid
sequenceDiagram
    actor Fan as Fan (Author)
    actor Follower as Follower (Club Member)
    participant App as ArenaClub Android App
    participant API as ArenaClub API (FastAPI)
    participant Store as Bounded Post and Follow Store
    participant Feed as Feed Blender and Cache

    Fan->>App: Submit Victory Stat (club_id, sport, headline, stats)
    App->>API: POST /v1/posts (with optional X-Request-ID)
    API->>Store: Validate schema (max 10 scalar stats) and append
    alt Store exceeds 5000 posts
        Store-->>Store: Evict oldest post (FIFO)
    end
    Store-->>API: Return created post_id and timestamp
    API-->>App: 201 Created (X-Request-ID, X-Response-Time-Ms)

    Follower->>App: Pull to Refresh Home Feed
    App->>API: GET /v1/feed?user_id=follower_1&limit=20
    API->>Store: Fetch followed clubs, recent club posts, and popularity
    Store-->>Feed: Return candidate moments
    Feed-->>API: Deterministic blended order (followed, recent, fallback)
    API-->>App: 200 OK (X-Request-ID, X-Response-Time-Ms)
    App-->>Follower: Render updated victory stat card
```

---

## Components (Synced with Repository Layout)

| Path | Responsibility | Notes |
| --- | --- | --- |
| `apps/android/` | Kotlin and Jetpack Compose Material 3 client | Uses Firebase Auth and Firestore without hardcoded fallback user IDs. Currently retains legacy package `com.mlbfanconnect.app` until Firebase is re-registered for `com.arenaclub.app`. |
| `services/recommendation-api/` | Stateless FastAPI backend service (`python:3.14-slim`) | Loads validated JSON index once at startup; exposes health probes and recommendation routes on this branch, with fan-club/post/feed routes tracked on `feat/arenaclub-core-api`. |
| `services/recommendation-api/src/recommendation_api/data_pipeline.py` | Streaming `O(n)` JSON/JSONL ETL | Produces compact JSON artifacts (`user_players`, `player_content`, `popular_content`) with deduplicated sets. |
| `scripts/generate_sample_data.py` | Local dev and CI event generator | Emits deterministic synthetic JSONL events with zero copyrighted logos or scraped data. |
| `docker-compose.yml` & `services/recommendation-api/Dockerfile` | Hardened single-container runtime | Non-root UID `10001`, `read_only: true`, `tmpfs: /tmp`, `cap_drop: [ALL]`, `256m` memory cap, `0.5` CPU, `/healthz` healthcheck. |
| `docs/assets/app-icon.jpg` | Brand icon asset | Embedded in `README.md`. |
| `docs/product/` | Product discovery docs | `01-market-research.md`, `02-user-research.md`, `03-prd.md`, `04-prd-review.md`. |

---

## API Contract Overview

| Endpoint | Purpose | Status in Repository |
| --- | --- | --- |
| `GET /healthz` | Liveness probe confirming process responsiveness | Active on current branch |
| `GET /readyz` | Readiness probe returning `503` until index is loaded | Active on current branch |
| `GET /v1/recommendations` | Personalized recommendations (`user_id` or legacy `userid`, `limit <= 50`) | Active on current branch |
| `POST /v1/recommendations` | JSON body recommendation lookup | Active on current branch |
| `GET /` | Backward-compatible route for legacy callers | Active on current branch |
| `GET /v1/clubs` | List Cricket/Football fan clubs with optional `sport` filter | On sibling branch `feat/arenaclub-core-api` |
| `GET /v1/clubs/{club_id}/posts` | Club victory-stat feed (`limit <= 50`, newest first) | On sibling branch `feat/arenaclub-core-api` |
| `POST /v1/posts` | Share victory-stat post (bounded stats dict, 5,000-post FIFO cap) | On sibling branch `feat/arenaclub-core-api` |
| `POST /v1/posts/{post_id}/like` | Increment post likes (`404` if missing) | On sibling branch `feat/arenaclub-core-api` |
| `POST /v1/clubs/{club_id}/follow` | Follow club to personalize home feed immediately | On sibling branch `feat/arenaclub-core-api` |
| `GET /v1/feed` | Personalized ArenaClub home feed blending follows, recency, and fallback | On sibling branch `feat/arenaclub-core-api` |

---

## Key Design Decisions

1. **JSON index + FastAPI instead of `pickle.load` serverless functions:** Eliminates arbitrary code execution risk, loads artifacts once at startup rather than per request, and serves deterministic results with bounded caching (`lru_cache(maxsize=1024)`).
2. **Single-container deployment:** There are no Kubernetes manifests in this repository. A single stateless container with bounded memory (`256Mi`) deploys cleanly to Cloud Run, Fly.io, Render, Railway, ECS, or a single VM without premature cluster complexity.
3. **Bounded in-memory v1 stores with explicit upgrade path:** Capping fan posts at 5,000 entries (FIFO eviction) and `stats` at 10 scalar key-value pairs guarantees predictable RAM usage for v1 demos and early validation. Production persistence (e.g., Postgres or Firestore) is deferred until post-MVP durability and multi-replica writes are required.
4. **License-first data strategy:** No scraped commercial feeds, copyrighted team logos, or non-commercial academic datasets are committed to git. Local testing uses synthetic fixtures; real-world Cricket and Football data requires verified attribution and commercial-use clearance.
5. **Deferred Android toolchain upgrade:** Upgrading `apps/android/` to newer AGP/Kotlin versions waits until a JDK and local `google-services.json` are available to verify builds cleanly in CI.

---

## Security, Privacy & Performance Guardrails

- **Client safety:** 5-second connect/read timeouts, URL-encoded query parameters, and a 1 MiB response ceiling on Android HTTP calls.
- **Server observability:** Every response returns `X-Request-ID` (caller value echoed if `<= 64` chars, otherwise safe UUID4 hex) and `X-Response-Time-Ms`.
- **Container isolation:** Non-root execution (`10001`), read-only filesystem, dropped Linux capabilities, `no-new-privileges:true`, and strict CPU/memory ceilings.
- **Secret hygiene:** `google-services.json` and `.env*` files are excluded from version control via `.gitignore`.
