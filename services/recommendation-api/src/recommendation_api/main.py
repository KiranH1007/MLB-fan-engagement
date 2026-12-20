"""FastAPI HTTP entrypoint for the MLB Fan Connect recommendation service."""

from __future__ import annotations

import logging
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

    def _get_recommender(request: Request) -> RecommenderService:
        service: RecommenderService | None = getattr(request.app.state, "recommender", None)
        if service is None:
            raise HTTPException(status_code=503, detail="Recommendation index not ready.")
        return service

    @app.get("/healthz", response_model=HealthResponse, tags=["ops"])
    def healthz() -> HealthResponse:
        """Liveness probe confirming the HTTP process is responsive."""
        return HealthResponse(status="ok", index_loaded=True)

    @app.get("/readyz", response_model=HealthResponse, tags=["ops"])
    def readyz(request: Request) -> HealthResponse:
        """Readiness probe confirming the recommendation index is loaded."""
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
        """Returns personalized content recommendations for a user."""
        resolved_user = (user_id or userid or "").strip()
        if not resolved_user:
            raise HTTPException(status_code=400, detail="Missing required query parameter: user_id")
        service = _get_recommender(request)
        items, source = service.recommend(resolved_user, limit=limit)
        return RecommendationResponse(user_id=resolved_user, recommendations=items, source=source)

    @app.post("/v1/recommendations", response_model=RecommendationResponse, tags=["recommendations"])
    def post_recommendations(request: Request, payload: RecommendationRequest) -> RecommendationResponse:
        """Returns personalized content recommendations from a JSON request body."""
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
