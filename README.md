<p align="center">
  <img src="docs/assets/app-icon.jpg" alt="ArenaClub icon" width="112" />
</p>

# ArenaClub

[![CI](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml/badge.svg)](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)
[![Kotlin / Compose](https://img.shields.io/badge/android-Kotlin%20%2B%20Compose-3DDC84.svg)](https://developer.android.com/compose)
[![License: MIT](https://img.shields.io/badge/license-MIT-black.svg)](LICENSE)

**Where Cricket and Football fans connect.** Follow athletes and fan clubs, share verified victory stats and match moments, run matchday polls, and keep up with a personalized home feed built around the teams you actually care about.

ArenaClub launches with **Cricket and Football** first, designed around open, commercially safe sports data and a fast, bounded-memory backend that runs in a single container.

---

## Fan Journey

```mermaid
flowchart TD
    A["Open ArenaClub App"] --> B["Choose Sports: Cricket and Football"]
    B --> C["Follow Fan Clubs and Athletes"]
    C --> D["Browse Personalized Home Feed"]
    D --> E{"Matchday Action"}
    E -->|"Celebrate"| F["Post Victory Stat or Match Moment"]
    E -->|"Engage"| G["React, Like, or Vote in Club Poll"]
    E -->|"Discover"| H["Explore Trending Club Feeds"]
    F --> I["Fan Club Feed Updates Immediately"]
    G --> I
    H --> C
    I --> D
```

## System Architecture

```mermaid
flowchart LR
    Android["Android Client (Kotlin and Compose)"] -->|"Auth and Profile"| Firebase["Firebase Auth and Firestore"]
    Android -->|"HTTPS GET and POST (5s timeout, 1 MiB cap)"| API["ArenaClub API (services/recommendation-api)"]
    OpenData["Open Sports Data (Cricsheet, OpenFootball, StatsBomb, Wikidata)"] -->|"License-Checked ETL"| ETL["data_pipeline.py (Streaming JSONL)"]
    Synthetic["scripts/generate_sample_data.py"] -->|"Local Dev and CI Events"| ETL
    ETL -->|"Validated JSON Artifact"| Store["In-Memory Index, Bounded Stores, and LRU Cache"]
    API --> Store
    Docker["Container Runtime (Non-Root, Read-Only FS)"] -->|"Probes: /healthz, /readyz"| API
```

| Guarantee | Implementation |
| --- | --- |
| Safe deserialization | Validated JSON index loaded once at startup (no `pickle.load`) |
| Bounded memory and latency | `lru_cache(maxsize=1024)`, `limit <= 50`, 5,000-post FIFO cap, 5s HTTP timeouts, 1 MiB client read cap |
| Deterministic feeds | Blended followed-club, recent victory-stat, and popularity fallback ordering with lexical tie-breaker |
| Container hardening | Non-root UID `10001`, read-only rootfs, dropped caps (`ALL`), `256Mi` memory limit |
| Observability | `X-Request-ID` correlation propagation and `X-Response-Time-Ms` on every response |

---

## Repository Layout

```text
.
├── apps/android/                  # Kotlin and Jetpack Compose Android client + adaptive vector icon
├── services/recommendation-api/   # ArenaClub FastAPI backend service + unit tests + Dockerfile
├── scripts/                       # Synthetic event generator for local development and CI
├── docs/                          # Architecture guide, app icon, and product discovery docs
│   ├── ARCHITECTURE.md            # End-to-end flows, system design, and sequence diagrams
│   ├── assets/app-icon.jpg        # ArenaClub app icon
│   └── product/                   # Market research, user research, PRD v1, and PRD review
├── .github/                       # CI workflow, CODEOWNERS, PR and Issue templates
├── docker-compose.yml             # Local container stack
└── Makefile                       # Common dev, test, lint, and build targets
```

---

## Quick Start

```bash
# 1. Run unit and ASGI contract tests (Python 3.12+; CI targets 3.14)
python -m unittest discover -s services/recommendation-api/tests -v

# 2. Generate synthetic fan events and build a validated JSON index
python scripts/generate_sample_data.py --output artifacts/synthetic_events.jsonl
PYTHONPATH=services/recommendation-api/src python -m recommendation_api.data_pipeline \
  --input artifacts/synthetic_events.jsonl --output artifacts/recommendation_index.json

# 3. Start the ArenaClub API locally
pip install -r services/recommendation-api/requirements.txt
python -m uvicorn recommendation_api.main:app --app-dir services/recommendation-api/src --reload --port 8080
# Open http://127.0.0.1:8080/ for the interactive ArenaClub web preview, or /docs for Swagger UI

# Or run via Docker Compose
docker compose up --build
```

### API Surface

All core health, recommendation, fan-club, victory-stat post, like, follow, and personalized feed routes are active on this branch.

| Method | Path | Purpose | Status |
| --- | --- | --- | --- |
| `GET` | `/healthz` | Liveness probe | Active |
| `GET` | `/readyz` | Readiness probe with index counts | Active |
| `GET` | `/v1/recommendations?user_id=<id>&limit=10` | Personalized content recommendations (`userid` alias supported) | Active |
| `POST` | `/v1/recommendations` | JSON body `{"user_id": "<id>", "limit": 10}` | Active |
| `GET` | `/` | Backward-compatible route for legacy callers | Active |
| `GET` | `/v1/clubs?sport=cricket\|football` | List fan clubs with follower counts and sport filter | `feat/arenaclub-core-api` |
| `GET` | `/v1/clubs/{club_id}/posts?limit=20` | List victory-stat posts for a club (`limit <= 50`, newest first) | `feat/arenaclub-core-api` |
| `POST` | `/v1/posts` | Share a victory-stat post (`stats` capped at 10 scalar entries, 5,000-post FIFO cap) | `feat/arenaclub-core-api` |
| `POST` | `/v1/posts/{post_id}/like` | Increment like count (`404` if post does not exist) | `feat/arenaclub-core-api` |
| `POST` | `/v1/clubs/{club_id}/follow` | Follow a club so its moments appear in the fan's feed | `feat/arenaclub-core-api` |
| `GET` | `/v1/feed?user_id=<id>&limit=20` | Personalized home feed blending followed clubs, recent stats, and popular fallback | `feat/arenaclub-core-api` |

Example request against the currently active baseline endpoint:

```bash
curl -s "http://127.0.0.1:8080/v1/recommendations?user_id=demo_user&limit=3"
```

```json
{
  "user_id": "demo_user",
  "recommendations": [
    "video:last-over-yorker-spell",
    "video:stoppage-time-winner",
    "article:high-press-transition-analysis"
  ],
  "source": "personalized"
}
```

### Configuration

All settings use the `REC_API_` prefix (see [`config.py`](services/recommendation-api/src/recommendation_api/config.py)):

| Variable | Default | Description |
| --- | --- | --- |
| `REC_API_ENVIRONMENT` | `prod` | Deployment environment label |
| `REC_API_INDEX_PATH` | unset | Path to validated JSON recommendation index |
| `REC_API_ALLOW_SAMPLE_DATA` | `true` | Serve built-in demo index if `INDEX_PATH` is unset or missing |
| `REC_API_DEFAULT_LIMIT` | `10` | Default result count (`1..50`) |
| `REC_API_MAX_LIMIT` | `50` | Hard upper bound on returned items (`1..100`) |
| `REC_API_REQUEST_TIMEOUT_SECONDS` | `5.0` | Upstream I/O timeout budget |
| `REC_API_CORS_ORIGINS` | `""` | Comma-separated allowed CORS origins |

### Android Client

`apps/android/` contains the Kotlin and Jetpack Compose client (`com.arenaclub.app`), wired to the live ArenaClub endpoints (`/v1/clubs`, `/v1/feed`, `/v1/posts`, `/like`, `/follow`) via `ArenaClubApiClient`. Register `com.arenaclub.app` in Firebase, place `google-services.json` locally at `apps/android/app/google-services.json`, and start the backend on port `8080` — debug builds default to `http://10.0.2.2:8080` (override via `-PARENA_CLUB_API_URL=https://your-host`). Release builds enforce HTTPS (`usesCleartextTraffic="false"`).

---

## Sports Data Strategy (Cricket & Football First)

- **Local dev and CI:** Deterministic, trademark-free synthetic events from [`scripts/generate_sample_data.py`](scripts/generate_sample_data.py) (zero proprietary logos, scraped feeds, or real-player impersonation).
- **Open-data roadmap:** Cricket and Football ingestion targets license-verified open sources — **Cricsheet** (`ODC-BY` / `CC BY 4.0`), **OpenFootball** (`CC0 1.0`), and **Wikidata** (`CC0 1.0`). **StatsBomb Open Data** is non-commercial only without a paid license and is excluded from commercial builds. See [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) for exact license matrices and schema mappings.
- **Excluded sources:** Scraped commercial scoreboards (e.g., proprietary match pages without redistribution rights) and non-commercial research datasets are intentionally excluded.

---

## Product & Engineering Docs

- **Architecture:** [Architecture Overview & Flowcharts](docs/ARCHITECTURE.md)
- **Product Discovery (`docs/product/`):** [PRD v1](docs/product/03-prd.md) · [PRD Review](docs/product/04-prd-review.md) · [Market Research](docs/product/01-market-research.md) *(ArenaClub update on `docs/arenaclub-data-and-market`)* · [User Research](docs/product/02-user-research.md) *(ArenaClub update on `docs/arenaclub-data-and-market`)*
- **Governance:** [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Code of Conduct](CODE_OF_CONDUCT.md)

Licensed under [MIT](LICENSE).
