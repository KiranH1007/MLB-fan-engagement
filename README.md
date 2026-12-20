<p align="center">
  <img src="docs/assets/app-icon.jpg" alt="App Icon" width="112" />
</p>

# Fan Engagement AI Middleware

[![CI](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml/badge.svg)](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/)
[![Kotlin / Compose](https://img.shields.io/badge/android-Kotlin%20%2B%20Compose-3DDC84.svg)](https://developer.android.com/compose)
[![License: MIT](https://img.shields.io/badge/license-MIT-black.svg)](LICENSE)

Sport- and vertical-agnostic **AI fan engagement middleware** — ingest user interaction events, serve low-latency personalized content recommendations over REST, and plug into any mobile, web, or media client (shown here with a reference Kotlin/Jetpack Compose Android client and hardened Kubernetes deployment).

## Architecture

```mermaid
flowchart LR
    App["Android App<br/>apps/android"] -->|"Firebase Auth / Firestore"| Firebase["Firebase"]
    App -->|"HTTPS GET/POST<br/>5s timeout, 1 MiB cap"| API["Recommendation API<br/>services/recommendation-api"]
    Pipe["data_pipeline.py<br/>O(n) streaming ETL"] -->|"JSON index artifact"| Mem["In-Memory Index<br/>+ LRU Cache (1024)"]
    API --> Mem
    K8s["Kubernetes (PSA Restricted)<br/>infra/k8s"] -->|"Probes: /healthz, /readyz"| API
```

| Guarantee | Implementation |
| --- | --- |
| Safe deserialization | Validated JSON index loaded once at startup (no `pickle.load`) |
| Bounded memory & latency | `lru_cache(maxsize=1024)`, `limit <= 50`, 5s HTTP timeouts, 1 MiB client read cap |
| Deterministic ranking | Sorted by global popularity rank with lexical tie-breaker |
| Zero-trust runtime | Non-root UID `10001`, read-only rootfs, PSA `restricted`, default-deny `NetworkPolicy` |
| Observability | `X-Request-ID` correlation propagation and `X-Response-Time-Ms` on every response |

## Layout

```text
.
├── apps/android/                  # Android client (com.mlbfanconnect.app) + adaptive vector icon
├── services/recommendation-api/   # FastAPI recommendation service + tests + Dockerfile
├── scripts/                       # Trademark-free synthetic event generator
├── notebooks/                     # Open-data recommendation walkthrough notebook
├── infra/k8s/                     # Kustomize manifests (Namespace, Deployment, Service, HPA, PDB, NetworkPolicy)
├── docs/                          # Architecture guide, ADRs, and original brand assets
├── .github/                       # CI workflow, CODEOWNERS, PR & Issue templates
├── docker-compose.yml             # Local container stack
└── Makefile                       # Common dev and ops targets
```

## Quick Start

### Recommendation API

```bash
# Run unit and ASGI contract tests (Python 3.12+; CI targets 3.14)
python -m unittest discover -s services/recommendation-api/tests -v

# Start locally
pip install -r services/recommendation-api/requirements.txt
PYTHONPATH=services/recommendation-api/src uvicorn recommendation_api.main:app --reload --port 8080

# Generate trademark-free synthetic events and build a JSON recommendation index
python scripts/generate_sample_data.py --output artifacts/synthetic_events.jsonl
PYTHONPATH=services/recommendation-api/src python -m recommendation_api.data_pipeline \
  --input artifacts/synthetic_events.jsonl --output artifacts/recommendation_index.json

# Or run via Docker Compose
docker compose up --build
```

### API Reference

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/healthz` | Liveness probe |
| `GET` | `/readyz` | Readiness probe with index counts |
| `GET` | `/v1/recommendations?user_id=<id>&limit=10` | Personalized feed (`userid` alias supported) |
| `POST` | `/v1/recommendations` | JSON body `{"user_id": "<id>", "limit": 10}` |
| `GET` | `/` | Backward-compatible route for legacy Cloud Function callers |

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

### Android Client

- Package / Application ID: `com.mlbfanconnect.app`
- Place your Firebase config at `apps/android/app/google-services.json` (gitignored; register `com.mlbfanconnect.app`).
- Override the backend URL at build time with `-PRECOMMENDATION_API_URL=https://your-host/v1/recommendations`.

### Kubernetes

```bash
kubectl kustomize infra/k8s
kubectl apply --dry-run=client -k infra/k8s
```

Deploys into namespace `mlb-fan-connect` with `pod-security.kubernetes.io/enforce: restricted`, default-deny `NetworkPolicy`, CPU/memory requests & limits, HPA (`2–8` replicas), and PDB (`minAvailable: 1`).

## Documentation & History

- [Architecture](docs/ARCHITECTURE.md)
- [ADR 001 — Monorepo & FastAPI Service](docs/ADRs/001-monorepo-and-recommendation-service.md)
- [ADR 002 — Dec 2026 Runtime, PSA Restricted & Upgrade Path](docs/ADRs/002-dec-2026-runtime-and-psa-restricted.md)
- [ADR 003 — Open-Data Pivot & Original Brand Assets](docs/ADRs/003-open-data-and-brand-assets.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md) · [Security Policy](SECURITY.md) · [Code of Conduct](CODE_OF_CONDUCT.md)
- Legacy prototype branches are archived under git tag `archive/legacy-colab-prototype`.

## Demo & Data Policy

[![Demo Video](https://img.youtube.com/vi/mAoGGpBMq9g/0.jpg)](https://youtu.be/mAoGGpBMq9g)

No restricted hackathon or proprietary league datasets are bundled or referenced. Local demos use synthetic events from [`scripts/generate_sample_data.py`](scripts/generate_sample_data.py); production deployments plug into your own first-party event streams, permissively licensed open datasets, or commercially licensed content/data feeds. Licensed under [MIT](LICENSE).
