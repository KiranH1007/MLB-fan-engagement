"""FastAPI HTTP entrypoint for the Fan Engagement AI recommendation middleware."""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings
from .models import HealthResponse, RecommendationRequest, RecommendationResponse
from .recommender import RecommenderService, build_sample_index, load_index_from_json

logger = logging.getLogger(__name__)


def _load_service(settings: Settings) -> RecommenderService:
    """Loads the recommender index once during application startup."""
    if settings.index_path is not None and settings.index_path.exists():
        logger.info("Loading recommendation index from %s", settings.index_path)
        return RecommenderService(load_index_from_json(settings.index_path))
    if settings.allow_sample_data:
        logger.warning("Index path unset or missing; falling back to sample dataset.")
        return RecommenderService(build_sample_index())
    raise RuntimeError("Recommendation index missing and REC_API_ALLOW_SAMPLE_DATA is false.")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Builds and configures the FastAPI application instance.

    Args:
        settings: Optional settings override (useful for unit tests).

    Returns:
        Configured FastAPI application.
    """
    cfg = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = cfg
        app.state.recommender = _load_service(cfg)
        yield

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        lifespan=lifespan,
    )

    if cfg.cors_origins.strip():
        origins = [origin.strip() for origin in cfg.cors_origins.split(",") if origin.strip()]
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type", "Accept"],
        )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        """Attaches correlation ID and latency headers to every HTTP response.

        Args:
            request: Incoming ASGI HTTP request.
            call_next: Next middleware or route handler in the stack.

        Returns:
            HTTP response enriched with ``X-Request-ID`` and ``X-Response-Time-Ms``.
        """
        # Honor caller-supplied correlation ID when bounded; generate one otherwise.
        incoming_id = request.headers.get("X-Request-ID", "").strip()
        request_id = incoming_id if 0 < len(incoming_id) <= 64 else uuid.uuid4().hex
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response

    def _get_recommender(request: Request) -> RecommenderService:
        service: RecommenderService | None = getattr(request.app.state, "recommender", None)
        if service is None:
            raise HTTPException(status_code=503, detail="Recommendation index not ready.")
        return service

    @app.get("/healthz", response_model=HealthResponse, tags=["ops"])
    def healthz() -> HealthResponse:
        """Liveness probe confirming the HTTP process is responsive.

        Returns:
            Basic health payload with ``status="ok"``.
        """
        return HealthResponse(status="ok", index_loaded=True)

    @app.get("/readyz", response_model=HealthResponse, tags=["ops"])
    def readyz(request: Request) -> HealthResponse:
        """Readiness probe confirming the recommendation index is loaded.

        Args:
            request: Current HTTP request carrying application state.

        Returns:
            Readiness payload including indexed user and popular item counts.
        """
        service = _get_recommender(request)
        return HealthResponse(
            status="ready",
            index_loaded=True,
            user_count=service.user_count,
            popular_count=service.popular_count,
        )

    @app.get("/v1/recommendations", response_model=RecommendationResponse, tags=["recommendations"])
    def get_recommendations(
        request: Request,
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
        userid: str | None = Query(default=None, min_length=1, max_length=128, include_in_schema=False),
        limit: int = Query(default=cfg.default_limit, ge=1, le=cfg.max_limit),
    ) -> RecommendationResponse:
        """Returns personalized content recommendations for a user.

        Args:
            request: Current HTTP request carrying application state.
            user_id: Primary query parameter identifying the fan.
            userid: Legacy query alias kept for Cloud Function compatibility.
            limit: Maximum number of content IDs to return.

        Returns:
            Ordered recommendation payload and ranking source strategy.

        Raises:
            HTTPException: 400 if no user identifier is provided.
        """
        resolved_user = (user_id or userid or "").strip()
        if not resolved_user:
            raise HTTPException(status_code=400, detail="Missing required query parameter: user_id")
        service = _get_recommender(request)
        items, source = service.recommend(resolved_user, limit=limit)
        return RecommendationResponse(user_id=resolved_user, recommendations=items, source=source)

    @app.post("/v1/recommendations", response_model=RecommendationResponse, tags=["recommendations"])
    def post_recommendations(request: Request, payload: RecommendationRequest) -> RecommendationResponse:
        """Returns personalized content recommendations from a JSON request body.

        Args:
            request: Current HTTP request carrying application state.
            payload: Validated request body containing ``user_id`` and ``limit``.

        Returns:
            Ordered recommendation payload and ranking source strategy.
        """
        bounded_limit = min(payload.limit, cfg.max_limit)
        service = _get_recommender(request)
        items, source = service.recommend(payload.user_id, limit=bounded_limit)
        return RecommendationResponse(user_id=payload.user_id, recommendations=items, source=source)

    @app.get("/", response_model=RecommendationResponse, include_in_schema=False)
    def legacy_root_recommendations(
        request: Request,
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
        userid: str | None = Query(default=None, min_length=1, max_length=128),
        limit: int = Query(default=cfg.default_limit, ge=1, le=cfg.max_limit),
    ) -> RecommendationResponse:
        """Backward-compatible endpoint matching the legacy Cloud Function contract."""
        return get_recommendations(request=request, user_id=user_id, userid=userid, limit=limit)

    return app


app = create_app()
