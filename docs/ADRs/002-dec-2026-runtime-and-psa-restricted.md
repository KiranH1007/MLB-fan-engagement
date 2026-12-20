# ADR 002: Dec 2026 Runtime, PSA Restricted, and Planned Mobile Upgrade

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

Following the initial monorepo cleanup (ADR 001), we audited the stack against late-2026 production defaults: Python 3.14 runtime support, Kubernetes Pod Security Admission (`restricted`) with default-deny networking, per-request correlation tracing, and Android toolchain currency.

## Decision

1. **Upgrade service container and CI to Python 3.14 (`python:3.14-slim`)** with `PYTHONUTF8=1` and BuildKit pip cache mounts, while keeping `requires-python = ">=3.12"` for broad local compatibility.
2. **Enforce namespace-level Pod Security Admission (`restricted`) and default-deny `NetworkPolicy`:**
   - Added `infra/k8s/namespace.yaml` with `enforce`/`audit`/`warn: restricted`.
   - Added `infra/k8s/networkpolicy.yaml` allowing only ingress TCP `8080` and egress DNS (`53`).
3. **Add lightweight request observability middleware:** Propagates bounded caller `X-Request-ID` headers (or generates a UUID4 hex) and emits `X-Response-Time-Ms` on every response with zero extra dependencies.
4. **Defer Android AGP 9.x / Kotlin 2.2 / Compose BOM `2026.11.01` migration:** AGP 9 removes the standalone `kotlin-android` plugin and cannot be safely validated without a local JDK and `google-services.json`. Upgrading unverified would risk breaking builds.

## Consequences

- **Positive:** Verified Python 3.14 alignment across local dev, Docker, and CI; zero-trust Kubernetes baseline (`PSA restricted` + `NetworkPolicy`); built-in latency/trace headers.
- **Follow-up:** Once a CI secret supplies `google-services.json` and JDK 17/21 is available, migrate `apps/android/` to AGP 9.x (built-in Kotlin), Kotlin 2.2.x, and Compose BOM `2026.11.01`, and consider Gateway API (`HTTPRoute` + `ReferenceGrant`) for ingress.
