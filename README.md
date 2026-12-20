<p align="center">
  <img src="docs/assets/app-icon.jpg" alt="PulseFeed icon" width="112" />
</p>

# PulseFeed

[![CI](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml/badge.svg)](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)
[![Kotlin / Compose](https://img.shields.io/badge/android-Kotlin%20%2B%20Compose-3DDC84.svg)](https://developer.android.com/compose)
[![License: MIT](https://img.shields.io/badge/license-MIT-black.svg)](LICENSE)

**Real-time personalization and feed ranking API** for content, media, and live-event apps — single-container deployment, deterministic ranking, safe JSON ingestion, and zero third-party data lock-in.

## Architecture

```mermaid
flowchart LR
    Client["Client App (Web / Mobile)<br/>Ref: apps/android"] -->|"HTTPS GET/POST<br/>5s timeout, 1 MiB cap"| API["PulseFeed Ranking API<br/>services/recommendation-api"]
    Pipe["data_pipeline.py<br/>O(n) streaming ETL"] -->|"Validated JSON index"| Mem["In-Memory Index<br/>+ LRU Cache (1024)"]
    API --> Mem
    Docker["Container Runtime (non-root)<br/>Dockerfile / docker-compose.yml"] -->|"Probes: /healthz, /readyz"| API
```

| Guarantee | Implementation |
| --- | --- |
| Safe deserialization | Validated JSON index loaded once at startup (no `pickle.load`) |
| Bounded memory & latency | `lru_cache(maxsize=1024)`, `limit <= 50`, 5s HTTP timeouts, 1 MiB client read cap |
| Deterministic ranking | Sorted by global popularity rank with lexical tie-breaker |
| Container hardening | Non-root UID `10001`, read-only rootfs, dropped caps (`ALL`), `256Mi` memory limit |
| Observability | `X-Request-ID` correlation propagation and `X-Response-Time-Ms` on every response |

## Repository Layout

```text
.
├── services/recommendation-api/   # PulseFeed FastAPI ranking service + tests + Dockerfile
├── apps/android/                  # Reference Kotlin/Jetpack Compose client + adaptive vector icon
├── scripts/                       # Synthetic JSONL event generator for local dev & CI
├── docs/                          # Product docs (Market Research, User Research, PRD, Review) & Architecture
├── .github/                       # CI workflow, CODEOWNERS, PR & Issue templates
├── docker-compose.yml             # Local container stack
└── Makefile                       # Common dev and ops targets
```

## Quick Start

```bash
# 1. Run unit and ASGI contract tests (Python 3.12+; CI targets 3.14)
python -m unittest discover -s services/recommendation-api/tests -v

# 2. Generate synthetic interaction events and build a JSON index
python scripts/generate_sample_data.py --output artifacts/synthetic_events.jsonl
PYTHONPATH=services/recommendation-api/src python -m recommendation_api.data_pipeline \
  --input artifacts/synthetic_events.jsonl --output artifacts/recommendation_index.json

# 3. Start the ranking API locally
pip install -r services/recommendation-api/requirements.txt
PYTHONPATH=services/recommendation-api/src uvicorn recommendation_api.main:app --reload --port 8080

# Or run via Docker Compose
docker compose up --build
```

### API Reference

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/healthz` | Liveness probe |
| `GET` | `/readyz` | Readiness probe with index counts |
| `GET` | `/v1/recommendations?user_id=<id>&limit=10` | Ranked feed (`userid` alias supported) |
| `POST` | `/v1/recommendations` | JSON body `{"user_id": "<id>", "limit": 10}` |
| `GET` | `/` | Backward-compatible route for legacy callers |

```bash
curl -s "http://127.0.0.1:8080/v1/recommendations?user_id=demo_user&limit=3"
```

```json
{
  "user_id": "demo_user",
  "recommendations": [
    "video:ninth-inning-walkoff",
    "video:upper-deck-homer",
    "article:season-mvp-race-update"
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
| `REC_API_ALLOW_SAMPLE_DATA` | `true` | Serve built-in demo index if `INDEX_PATH` is unset/missing |
| `REC_API_DEFAULT_LIMIT` | `10` | Default result count (`1..50`) |
| `REC_API_MAX_LIMIT` | `50` | Hard upper bound on returned items (`1..100`) |
| `REC_API_REQUEST_TIMEOUT_SECONDS` | `5.0` | Upstream I/O timeout budget |
| `REC_API_CORS_ORIGINS` | `""` | Comma-separated allowed CORS origins |

### Reference Android Client

`apps/android/` holds the reference Kotlin/Jetpack Compose client (currently using package `com.mlbfanconnect.app`; queued to rename to `com.pulsefeed.app` once Firebase is re-registered). Supply `apps/android/app/google-services.json` and override the backend URL via `-PRECOMMENDATION_API_URL=https://your-host/v1/recommendations`.

## Open-Source Data Strategy

- **Local dev & CI:** Deterministic synthetic events from [`scripts/generate_sample_data.py`](scripts/generate_sample_data.py).
- **Offline benchmarks (commercial-safe):** **KuaiRec** (`CC-BY 4.0`) and **RetailRocket** (`CC-BY 4.0` via Zenodo) — attribution required. Non-commercial datasets (MovieLens, MIND) and restricted hackathon dumps are intentionally excluded.
- **Production:** First-party user interaction events owned by the deploying app.

## Product & Engineering Docs

- **Product Discovery (`docs/product/`):** [Market Research](docs/product/01-market-research.md) · [User Research Plan](docs/product/02-user-research.md) · [PRD v1](docs/product/03-prd.md) · [PRD Review](docs/product/04-prd-review.md)
- **Engineering:** [Architecture](docs/ARCHITECTURE.md)
- **Governance:** [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Code of Conduct](CODE_OF_CONDUCT.md)

Licensed under [MIT](LICENSE).
