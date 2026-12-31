"""Pydantic request and response schemas for the ArenaClub API."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SportType = Literal["cricket", "football"]
StatValue = int | float | str | bool
FeedReason = Literal["followed_club", "followed_athlete", "trending"]

MAX_STATS_ENTRIES = 10
MAX_STAT_KEY_LEN = 40
MAX_STAT_STR_LEN = 64
MAX_TAGS_COUNT = 10
MAX_TAG_LEN = 32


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


class ClubSummary(BaseModel):
    """Fan club summary with live follower and post counts."""

    club_id: str
    name: str
    sport: SportType
    city: str
    tagline: str
    athlete_ids: list[str]
    follower_count: int
    post_count: int


class ClubListResponse(BaseModel):
    """Response payload listing ArenaClub fan clubs."""

    clubs: list[ClubSummary]
    total: int
    sport_filter: SportType | None = None


class PostCreateRequest(BaseModel):
    """Validated request body for sharing a fan victory-stat post.

    Attributes:
        author_id: Unique fan or creator identifier.
        club_id: Target fan club identifier.
        sport: Sport label matching the target club.
        headline: Short match moment or victory-stat headline.
        stats: Bounded dict (``<= 10`` entries) of scalar stat key/value pairs.
        tags: Optional discovery tags (``<= 10`` entries, deduplicated).
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    author_id: str = Field(..., min_length=1, max_length=128)
    club_id: str = Field(..., min_length=1, max_length=64)
    sport: SportType
    headline: str = Field(..., min_length=3, max_length=240)
    stats: dict[str, StatValue] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)

    @field_validator("stats")
    @classmethod
    def validate_stats(cls, value: dict[str, StatValue]) -> dict[str, StatValue]:
        """Enforces bounded entry count, clean keys, and finite scalar values."""
        if len(value) > MAX_STATS_ENTRIES:
            raise ValueError(f"stats must contain at most {MAX_STATS_ENTRIES} entries.")
        cleaned: dict[str, StatValue] = {}
        for raw_key, raw_val in value.items():
            key = raw_key.strip()
            if not key or len(key) > MAX_STAT_KEY_LEN:
                raise ValueError(f"stat keys must be 1-{MAX_STAT_KEY_LEN} non-blank characters.")
            if isinstance(raw_val, float) and not math.isfinite(raw_val):
                raise ValueError(f"stat value for '{key}' must be a finite number.")
            if isinstance(raw_val, str) and len(raw_val) > MAX_STAT_STR_LEN:
                raise ValueError(f"stat string value for '{key}' must be <= {MAX_STAT_STR_LEN} characters.")
            cleaned[key] = raw_val
        return cleaned

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        """Normalizes, bounds, and deduplicates post tags."""
        if len(value) > MAX_TAGS_COUNT:
            raise ValueError(f"tags must contain at most {MAX_TAGS_COUNT} items.")
        deduped: list[str] = []
        seen: set[str] = set()
        for raw_tag in value:
            tag = raw_tag.strip().lower()
            if not tag:
                continue
            if len(tag) > MAX_TAG_LEN:
                raise ValueError(f"each tag must be <= {MAX_TAG_LEN} characters.")
            if tag not in seen:
                seen.add(tag)
                deduped.append(tag)
        return deduped


class PostResponse(BaseModel):
    """Serialized victory-stat post."""

    post_id: str
    author_id: str
    club_id: str
    sport: SportType
    headline: str
    stats: dict[str, StatValue]
    tags: list[str]
    likes: int
    created_at: str


class ClubPostsResponse(BaseModel):
    """Response payload containing newest-first victory-stat posts for a club."""

    club_id: str
    posts: list[PostResponse]
    total: int


class LikeResponse(BaseModel):
    """Response payload returned after liking a post."""

    post_id: str
    likes: int


class FollowClubRequest(BaseModel):
    """Request body for following a fan club."""

    model_config = ConfigDict(str_strip_whitespace=True)

    user_id: str = Field(..., min_length=1, max_length=128)


class FollowClubResponse(BaseModel):
    """Response payload confirming a club follow update."""

    user_id: str
    club_id: str
    follower_count: int
    already_following: bool
    followed_club_ids: list[str]


class FeedItem(BaseModel):
    """Ranked ArenaClub home feed entry."""

    post: PostResponse
    reason: FeedReason
    score: int


class FeedResponse(BaseModel):
    """Personalized ArenaClub home feed payload."""

    user_id: str
    items: list[FeedItem]
    source: Literal["personalized", "popular_fallback"]
    followed_club_ids: list[str]
