# MLB Fan Connect

[![CI](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml/badge.svg)](https://github.com/KiranH1007/MLB-fan-engagement/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Enterprise-ready monorepo for **MLB Fan Connect** — a baseball fan engagement platform combining a Kotlin / Jetpack Compose Android client with an open-source FastAPI recommendation service, hardened containerization, Kubernetes manifests, and automated CI.

## Repository Structure

```text
.
├── apps/android/                  # Kotlin + Jetpack Compose Android client (com.mlbfanconnect.app)
├── services/recommendation-api/   # Open-source FastAPI recommendation service + tests + Dockerfile
├── notebooks/                     # Exploratory Colab data & recommendation notebook
├── infra/k8s/                     # Hardened Kustomize Kubernetes manifests (Deployment, HPA, PDB)
├── docs/                          # Architecture guide, ADRs, and brand assets
├── .github/                       # CI workflow, Dependabot, CODEOWNERS, PR/Issue templates
├── docker-compose.yml             # Local container runner
└── Makefile                       # Common developer commands
```

## Quick Start

### Recommendation API (Open Source FastAPI)

Run tests locally (Python 3.11+):

```bash
python -m unittest discover -s services/recommendation-api/tests -v
```

Start the API server locally:

```bash
pip install -r services/recommendation-api/requirements.txt
PYTHONPATH=services/recommendation-api/src uvicorn recommendation_api.main:app --reload --port 8080
```

Query endpoints:

```bash
curl "http://127.0.0.1:8080/healthz"
curl "http://127.0.0.1:8080/readyz"
curl "http://127.0.0.1:8080/v1/recommendations?user_id=demo_user&limit=5"
```

Or run with Docker Compose:

```bash
docker compose up --build
```

### Configuration (Environment Variables)

| Variable | Default | Description |
| --- | --- | --- |
| `REC_API_ENVIRONMENT` | `prod` | Deployment environment label |
| `REC_API_INDEX_PATH` | unset | Path to validated JSON recommendation index |
| `REC_API_ALLOW_SAMPLE_DATA` | `true` | Serve built-in demo index if `INDEX_PATH` is unset/missing |
| `REC_API_DEFAULT_LIMIT` | `10` | Default max items per request |
| `REC_API_MAX_LIMIT` | `50` | Hard upper bound on returned items |
| `REC_API_REQUEST_TIMEOUT_SECONDS` | `5.0` | Timeout budget for external I/O |
| `REC_API_CORS_ORIGINS` | `""` | Comma-separated allowed CORS origins |

### Android Client (`apps/android/`)

- **Application ID / Package:** `com.mlbfanconnect.app`
- **Requirements:** Android Studio + JDK 17 + Firebase `google-services.json` placed at `apps/android/app/google-services.json` (gitignored; register package `com.mlbfanconnect.app`).
- **Custom API Endpoint:** Pass `-PRECOMMENDATION_API_URL=https://your-host/v1/recommendations` to Gradle to point the client at your deployed FastAPI service.

## Kubernetes Deployment

Manifests live under [`infra/k8s/`](infra/k8s/) with non-root execution, read-only root filesystem, dropped Linux capabilities, startup/readiness/liveness probes, CPU/memory requests & limits, HPA, and PDB:

```bash
kubectl apply --dry-run=client -k infra/k8s
```

## Architecture & Decisions

- System overview: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- ADR 001 (monorepo layout, safe JSON index, FastAPI service): [`docs/ADRs/001-monorepo-and-recommendation-service.md`](docs/ADRs/001-monorepo-and-recommendation-service.md)
- Legacy prototype branches are preserved under git tag `archive/legacy-colab-prototype`.

## Demo Video

[![MLB Fan Connect Demo](https://img.youtube.com/vi/mAoGGpBMq9g/0.jpg)](https://youtu.be/mAoGGpBMq9g)

> Prototype demonstration recorded on the initial release (`v1.0.0`).

## Data Source

Initial fan interaction datasets originate from the [MajorLeagueBaseball/google-cloud-mlb-hackathon](https://github.com/MajorLeagueBaseball/google-cloud-mlb-hackathon) repository.

## Contributing & Security

- Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) before opening a pull request.
- Report vulnerabilities privately per [`SECURITY.md`](SECURITY.md).
- Licensed under the [MIT License](LICENSE).
