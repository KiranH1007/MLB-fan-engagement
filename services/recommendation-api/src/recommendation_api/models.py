"""Pydantic request and response schemas for the ZingSquad API."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SportType = Literal["cricket", "football"]
MediaType = Literal["none", "image", "video_link"]
StatValue = int | float | str | bool
FeedReason = Literal["followed_club", "followed_athlete", "trending"]

MAX_STATS_ENTRIES = 10
MAX_STAT_KEY_LEN = 40
MAX_STAT_STR_LEN = 64
MAX_TAGS_COUNT = 10
MAX_TAG_LEN = 32
MAX_MEDIA_DURATION_SECONDS = 120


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
    """Response payload listing ZingSquad fan clubs."""

    clubs: list[ClubSummary]
    total: int
    sport_filter: SportType | None = None


class PostCreateRequest(BaseModel):
    """Validated request body for sharing a fan victory-stat or media post.

    Attributes:
        author_id: Unique fan or creator identifier.
        club_id: Target fan club identifier.
        sport: Sport label matching the target club.
        headline: Short match moment or victory-stat headline.
        stats: Bounded dict (``<= 10`` entries) of scalar stat key/value pairs.
        tags: Optional discovery tags (``<= 10`` entries, deduplicated).
        media_type: ``none``, ``image``, or ``video_link`` (external clip link).
        media_url: Optional ``https://`` or ``http://`` media URL.
        media_caption: Optional short caption describing the fan moment.
        media_duration_seconds: Clip duration capped at ``120`` seconds (2 mins).
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    author_id: str = Field(..., min_length=1, max_length=128)
    club_id: str = Field(..., min_length=1, max_length=64)
    sport: SportType
    headline: str = Field(..., min_length=3, max_length=240)
    stats: dict[str, StatValue] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    media_type: MediaType = "none"
    media_url: str | None = Field(default=None, max_length=512)
    media_caption: str | None = Field(default=None, max_length=160)
    media_duration_seconds: int | None = Field(default=None, ge=1, le=MAX_MEDIA_DURATION_SECONDS)

    @field_validator("media_url")
    @classmethod
    def validate_media_url(cls, value: str | None) -> str | None:
        """Allows only safe http(s) URLs to prevent javascript:/data: injection."""
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("media_url must start with https:// or http://.")
        return cleaned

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
    """Serialized victory-stat and fan-moment post."""

    post_id: str
    author_id: str
    club_id: str
    sport: SportType
    headline: str
    stats: dict[str, StatValue]
    tags: list[str]
    likes: int
    created_at: str
    media_type: MediaType = "none"
    media_url: str | None = None
    media_caption: str | None = None
    media_duration_seconds: int | None = None


class ClubPostsResponse(BaseModel):
    """Response payload containing newest-first victory-stat posts for a club."""

    club_id: str
    posts: list[PostResponse]
    total: int


class LikeResponse(BaseModel):
    """Response payload returned after toggling a like on a post."""

    post_id: str
    likes: int
    liked: bool = True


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
    """Ranked ZingSquad home feed entry."""

    post: PostResponse
    reason: FeedReason
    score: int


class FeedResponse(BaseModel):
    """Personalized ZingSquad home feed payload."""

    user_id: str
    items: list[FeedItem]
    source: Literal["personalized", "popular_fallback"]
    followed_club_ids: list[str]
    preferred_sport: SportType | None = None


class CommentCreateRequest(BaseModel):
    """Payload for posting a comment on a victory-stat post."""

    model_config = ConfigDict(str_strip_whitespace=True)

    author_id: str = Field(..., min_length=1, max_length=128)
    body: str = Field(..., min_length=1, max_length=400)


class CommentResponse(BaseModel):
    """Serialized comment entry."""

    comment_id: str
    post_id: str
    author_id: str
    body: str
    created_at: str


class CommentListResponse(BaseModel):
    """Comments attached to a post."""

    post_id: str
    comments: list[CommentResponse]
    total: int


class PollVoteRequest(BaseModel):
    """Payload for voting on a match-day poll."""

    model_config = ConfigDict(str_strip_whitespace=True)

    user_id: str = Field(..., min_length=1, max_length=128)
    option_index: int = Field(..., ge=0, le=9)


class PollResponse(BaseModel):
    """Serialized match-day poll with fixture context and open/closed status."""

    poll_id: str
    match_id: str
    club_id: str
    sport: SportType
    team_a: str
    team_b: str
    venue: str
    match_starts_at: str
    match_ends_at: str
    match_status: Literal["upcoming", "live", "ended"]
    poll_kind: Literal["pre_match", "break", "post_match"]
    question: str
    options: list[str]
    counts: list[int]
    total_votes: int
    closes_at: str
    closes_label: str
    is_open: bool
    raw_votes_purged: bool
    user_vote: int | None = None


class PollCleanupResponse(BaseModel):
    """Result summary returned by the expired-vote TTL cleanup job."""

    polls_purged: int
    vote_rows_deleted: int


class PollListResponse(BaseModel):
    """Active match-day polls payload."""

    polls: list[PollResponse]
    total: int


class PollVoteResponse(BaseModel):
    """Confirmation payload returned after voting on a poll."""

    poll: PollResponse
    already_voted: bool
    xp_awarded: int


class LeaderboardEntryResponse(BaseModel):
    """Single ranked fan on the ZingSquad leaderboard."""

    rank: int
    user_id: str
    preferred_sport: SportType | None = None
    xp: int
    streak_days: int
    posts_count: int
    votes_count: int
    comments_count: int
    badge: str


class LeaderboardResponse(BaseModel):
    """Ranked ZingSquad fan leaderboard payload."""

    entries: list[LeaderboardEntryResponse]
    sport_filter: SportType | None = None


class ViewPostRequest(BaseModel):
    """Payload recording a unique post view."""

    model_config = ConfigDict(str_strip_whitespace=True)

    viewer_id: str = Field(..., min_length=1, max_length=128)


class ViewPostResponse(BaseModel):
    """Confirmation payload after recording a post view."""

    post_id: str
    unique_views: int
    counted: bool


class RewardTierStatus(BaseModel):
    """Merchandise or perk reward tier shown inside the fan profile."""

    coins_required: int
    label: str
    unlocked: bool


class ProfileWalletResponse(BaseModel):
    """Fan profile Zing Coins wallet and reward breakdown."""

    user_id: str
    preferred_sport: SportType | None = None
    arena_coins: int
    badge: str
    unique_views_received: int
    view_coins: int
    like_coins: int
    post_coins: int
    poll_coins: int
    comment_coins: int
    posts_count: int
    votes_count: int
    comments_count: int
    next_reward_name: str
    next_reward_target: int
    next_reward_remaining: int
    tiers: list[RewardTierStatus]


StoryReactionType = Literal["fire", "trophy", "clap", "zing"]


class StoryCreateRequest(BaseModel):
    """Request body for posting a 24-hour fan match story."""

    model_config = ConfigDict(str_strip_whitespace=True)

    author_id: str = Field(..., min_length=1, max_length=128)
    club_id: str = Field(..., min_length=1, max_length=64)
    sport: SportType
    caption: str = Field(..., min_length=2, max_length=160)
    media_type: MediaType = "none"
    media_url: str | None = Field(default=None, max_length=512)

    @field_validator("media_url")
    @classmethod
    def validate_story_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("media_url must start with https:// or http://.")
        return cleaned


class StoryReactionRequest(BaseModel):
    """Payload toggling a reaction on an active 24-hour story."""

    reaction: StoryReactionType
    user_id: str | None = Field(default=None, max_length=128)


class StoryResponse(BaseModel):
    """Active 24-hour story payload."""

    story_id: str
    author_id: str
    club_id: str
    sport: SportType
    caption: str
    media_type: MediaType = "none"
    media_url: str | None = None
    created_at: str
    expires_at: str
    hours_left: int
    reactions: dict[str, int]
    user_reactions: list[str] = Field(default_factory=list)


class StoryListResponse(BaseModel):
    """Active 24-hour stories listing."""

    stories: list[StoryResponse]
    total: int


SquadHostType = Literal["friends", "creator"]


class SquadCreateRequest(BaseModel):
    """Payload for creating a private friends or creator-hosted Squad Room."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=2, max_length=60)
    sport: SportType
    owner_id: str = Field(..., min_length=1, max_length=128)
    host_type: SquadHostType = "friends"
    youtube_url: str | None = Field(default=None, max_length=256)

    @field_validator("youtube_url")
    @classmethod
    def validate_youtube_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("youtube_url must start with https:// or http://.")
        return cleaned


class SquadJoinRequest(BaseModel):
    """Payload for joining a Squad Room via 6-character invite code."""

    model_config = ConfigDict(str_strip_whitespace=True)

    invite_code: str = Field(..., min_length=4, max_length=12)
    user_id: str = Field(..., min_length=1, max_length=128)


class SquadRoomResponse(BaseModel):
    """Serialized private or creator-hosted Squad Room."""

    room_id: str
    name: str
    sport: SportType
    owner_id: str
    host_type: SquadHostType
    invite_code: str
    invite_path: str
    youtube_url: str | None = None
    member_count: int
    joined: bool
    created_at: str


class SquadListResponse(BaseModel):
    """List of Squad Rooms visible to the active fan."""

    squads: list[SquadRoomResponse]
    total: int


class SquadReceiptResponse(BaseModel):
    """Shareable end-of-match receipt card for WhatsApp/Instagram."""

    room_id: str
    room_name: str
    invite_code: str
    sport: SportType
    match_label: str
    total_members: int
    top_caller: str
    accuracy_pct: int
    headline: str
    share_text: str
