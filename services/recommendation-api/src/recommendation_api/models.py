"""Pydantic request and response schemas for the recommendation API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RecommendationRequest(BaseModel):
    """Payload for POST recommendation queries.

    Attributes:
        user_id: Unique fan identifier.
        limit: Maximum number of content IDs to return.
    """

    user_id: str = Field(..., min_length=1, max_length=128, strip_whitespace=True)
    limit: int = Field(default=10, ge=1, le=50)


class RecommendationResponse(BaseModel):
    """Response payload containing ranked content IDs.

    Attributes:
        user_id: Queried fan identifier.
        recommendations: Ordered list of recommended content IDs.
        source: Strategy used (``personalized`` or ``popular_fallback``).
    """

    user_id: str
    recommendations: list[str]
    source: str


class HealthResponse(BaseModel):
    """Response payload for liveness and readiness probes."""

    status: str
    index_loaded: bool = False
    user_count: int = 0
    popular_count: int = 0
