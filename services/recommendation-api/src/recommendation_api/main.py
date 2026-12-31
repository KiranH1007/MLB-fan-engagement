"""FastAPI HTTP entrypoint for the ZingSquad multi-sport fan engagement API."""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse

from .club_store import ClubStore, PostSnapshot, build_default_club_store
from .engagement_store import (
    REWARD_TIERS,
    EngagementStore,
    build_default_engagement_store,
)
from .poll_store import COINS_PER_POLL_VOTE, MatchPollSnapshot, SquadRoomSnapshot, SqlitePollStore
from .web_ui import ZINGSQUAD_HTML
from .config import Settings
from .models import (
    ClubListResponse,
    ClubPostsResponse,
    ClubSummary,
    CommentCreateRequest,
    CommentListResponse,
    CommentResponse,
    FeedItem,
    FeedResponse,
    FollowClubRequest,
    FollowClubResponse,
    HealthResponse,
    LeaderboardEntryResponse,
    LeaderboardResponse,
    LikeResponse,
    PollCleanupResponse,
    PollListResponse,
    PollResponse,
    PollVoteRequest,
    PollVoteResponse,
    PostCreateRequest,
    PostResponse,
    ProfileWalletResponse,
    RecommendationRequest,
    RecommendationResponse,
    RewardTierStatus,
    SportType,
    SquadCreateRequest,
    SquadJoinRequest,
    SquadListResponse,
    SquadReceiptResponse,
    SquadRoomResponse,
    StoryCreateRequest,
    StoryListResponse,
    StoryReactionRequest,
    StoryResponse,
    ViewPostRequest,
    ViewPostResponse,
)
from .recommender import RecommenderService, build_sample_index, load_index_from_json

logger = logging.getLogger(__name__)


def _load_service(settings: Settings) -> RecommenderService:
    """Loads the recommender index once during application startup."""
    if settings.index_path is not None and settings.index_path.exists():
        logger.info("Loading recommendation index from %s", settings.index_path)
        return RecommenderService(load_index_from_json(settings.index_path))
    if settings.allow_sample_data:
        logger.info("Index path unset or missing; using built-in Cricket + Football sample dataset.")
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
        app.state.club_store = build_default_club_store(
            max_posts=cfg.max_posts,
            max_users=cfg.max_users_follows,
            max_follows_per_user=cfg.max_follows_per_user,
        )
        app.state.engagement_store = build_default_engagement_store()
        poll_store = SqlitePollStore(cfg.polls_db_path)
        purged, deleted = poll_store.purge_expired_votes()
        if purged or deleted:
            logger.info("Startup TTL cleanup purged %d expired polls (%d raw vote rows).", purged, deleted)
        app.state.poll_store = poll_store
        try:
            yield
        finally:
            poll_store.close()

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
            allow_methods=["GET", "POST", "DELETE"],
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

    def _get_club_store(request: Request) -> ClubStore:
        store: ClubStore | None = getattr(request.app.state, "club_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail="Club store not ready.")
        return store

    def _get_engagement_store(request: Request) -> EngagementStore:
        store: EngagementStore | None = getattr(request.app.state, "engagement_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail="Engagement store not ready.")
        return store

    def _get_poll_store(request: Request) -> SqlitePollStore:
        store: SqlitePollStore | None = getattr(request.app.state, "poll_store", None)
        if store is None:
            raise HTTPException(status_code=503, detail="Poll store not ready.")
        return store

    def _serialize_poll(poll: MatchPollSnapshot) -> PollResponse:
        return PollResponse(
            poll_id=poll.poll_id,
            match_id=poll.match_id,
            club_id=poll.club_id,
            sport=poll.sport,
            team_a=poll.team_a,
            team_b=poll.team_b,
            venue=poll.venue,
            match_starts_at=poll.match_starts_at,
            match_ends_at=poll.match_ends_at,
            match_status=poll.match_status,
            poll_kind=poll.poll_kind,
            question=poll.question,
            options=list(poll.options),
            counts=list(poll.counts),
            total_votes=poll.total_votes,
            closes_at=poll.closes_at,
            closes_label=poll.closes_label,
            is_open=poll.is_open,
            raw_votes_purged=poll.raw_votes_purged,
            user_vote=poll.user_vote,
        )

    def _serialize_post(post: PostSnapshot) -> PostResponse:
        return PostResponse(
            post_id=post.post_id,
            author_id=post.author_id,
            club_id=post.club_id,
            sport=post.sport,
            headline=post.headline,
            stats=post.stats,
            tags=list(post.tags),
            likes=post.likes,
            created_at=post.created_at,
            media_type=post.media_type,
            media_url=post.media_url,
            media_caption=post.media_caption,
            media_duration_seconds=post.media_duration_seconds,
        )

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

    @app.get("/v1/clubs", response_model=ClubListResponse, tags=["clubs"])
    def list_clubs(
        request: Request,
        sport: SportType | None = Query(default=None),
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
    ) -> ClubListResponse:
        """Lists ZingSquad fan clubs filtered by explicit sport or user preference."""
        store = _get_club_store(request)
        effective_sport = sport
        if effective_sport is None and user_id:
            effective_sport = _get_engagement_store(request).preferred_sport(user_id)
        snapshots = store.list_clubs(sport=effective_sport)
        clubs = [
            ClubSummary(
                club_id=c.club_id,
                name=c.name,
                sport=c.sport,
                city=c.city,
                tagline=c.tagline,
                athlete_ids=list(c.athlete_ids),
                follower_count=c.follower_count,
                post_count=c.post_count,
            )
            for c in snapshots
        ]
        return ClubListResponse(clubs=clubs, total=len(clubs), sport_filter=effective_sport)

    @app.get("/v1/clubs/{club_id}/posts", response_model=ClubPostsResponse, tags=["clubs"])
    def list_club_posts(
        request: Request,
        club_id: str,
        limit: int = Query(default=20, ge=1, le=50),
    ) -> ClubPostsResponse:
        """Lists victory-stat posts for a club ordered newest first.

        Args:
            request: Current HTTP request carrying application state.
            club_id: Target fan club identifier.
            limit: Maximum number of posts to return (``1..50``).

        Returns:
            Club post listing payload.

        Raises:
            HTTPException: 404 if ``club_id`` does not exist.
        """
        store = _get_club_store(request)
        try:
            snapshots = store.list_club_posts(club_id, limit=limit)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Club not found: {club_id}") from exc
        posts = [_serialize_post(p) for p in snapshots]
        return ClubPostsResponse(club_id=club_id, posts=posts, total=len(posts))

    @app.post("/v1/posts", response_model=PostResponse, status_code=201, tags=["posts"])
    def create_post(request: Request, payload: PostCreateRequest) -> PostResponse:
        """Publishes a new fan victory-stat post into the bounded in-memory store.

        Args:
            request: Current HTTP request carrying application state.
            payload: Validated post body including optional bounded scalar ``stats``.

        Returns:
            Created victory-stat post payload.

        Raises:
            HTTPException: 404 if ``club_id`` is missing, or 400 on sport mismatch.
        """
        store = _get_club_store(request)
        try:
            created = store.create_post(
                author_id=payload.author_id,
                club_id=payload.club_id,
                sport=payload.sport,
                headline=payload.headline,
                stats=payload.stats,
                tags=payload.tags,
                media_type=payload.media_type,
                media_url=payload.media_url,
                media_caption=payload.media_caption,
                media_duration_seconds=payload.media_duration_seconds,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Club not found: {payload.club_id}") from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _serialize_post(created)

    @app.post("/v1/posts/{post_id}/like", response_model=LikeResponse, tags=["posts"])
    def like_post(
        request: Request,
        post_id: str,
        user_id: str | None = Query(default=None, max_length=128),
    ) -> LikeResponse:
        """Toggles a like on a victory-stat post (tick/untick when ``user_id`` is provided)."""
        store = _get_club_store(request)
        try:
            likes, liked = store.like_post(post_id, user_id=user_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Post not found: {post_id}") from exc
        return LikeResponse(post_id=post_id, likes=likes, liked=liked)

    @app.post("/v1/clubs/{club_id}/follow", response_model=FollowClubResponse, tags=["clubs"])
    def follow_club(request: Request, club_id: str, payload: FollowClubRequest) -> FollowClubResponse:
        """Follows a fan club for ``user_id`` and updates personalized feed ranking.

        Args:
            request: Current HTTP request carrying application state.
            club_id: Target fan club identifier.
            payload: Request body identifying the fan.

        Returns:
            Updated follower count and follow status.

        Raises:
            HTTPException: 404 if ``club_id`` does not exist, or 400 on follow cap.
        """
        store = _get_club_store(request)
        try:
            follower_count, already_following, followed_ids = store.follow_club(payload.user_id, club_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Club not found: {club_id}") from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return FollowClubResponse(
            user_id=payload.user_id,
            club_id=club_id,
            follower_count=follower_count,
            already_following=already_following,
            followed_club_ids=followed_ids,
        )

    @app.delete("/v1/clubs/{club_id}/follow", response_model=FollowClubResponse, tags=["clubs"])
    def unfollow_club(
        request: Request,
        club_id: str,
        user_id: str = Query(..., min_length=1, max_length=128),
    ) -> FollowClubResponse:
        """Unfollows a fan club for ``user_id`` (idempotent)."""
        resolved_user = user_id.strip()
        if not resolved_user:
            raise HTTPException(status_code=400, detail="Missing required query parameter: user_id")
        try:
            follower_count, _, followed_ids = _get_club_store(request).unfollow_club(resolved_user, club_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Club not found: {club_id}") from exc
        return FollowClubResponse(
            user_id=resolved_user,
            club_id=club_id,
            follower_count=follower_count,
            already_following=False,
            followed_club_ids=followed_ids,
        )

    @app.get("/v1/feed", response_model=FeedResponse, tags=["feed"])
    def get_feed(
        request: Request,
        user_id: str = Query(..., min_length=1, max_length=128),
        limit: int = Query(default=20, ge=1, le=50),
    ) -> FeedResponse:
        """Returns a deterministic personalized ZingSquad home feed.

        Blends followed clubs, associated/indexed athletes, engagement likes,
        and recency, falling back to popular/recent posts for new fans.

        Args:
            request: Current HTTP request carrying application state.
            user_id: Non-empty fan identifier.
            limit: Maximum number of feed items to return (``1..50``).

        Returns:
            Ordered feed response with personalization reasons and source strategy.

        Raises:
            HTTPException: 400 if ``user_id`` is blank after trimming whitespace.
        """
        resolved_user = user_id.strip()
        if not resolved_user:
            raise HTTPException(status_code=400, detail="Missing required query parameter: user_id")
        store = _get_club_store(request)
        recommender: RecommenderService | None = getattr(request.app.state, "recommender", None)
        followed_athletes = recommender.followed_players(resolved_user) if recommender is not None else ()
        entries, source, followed_club_ids = store.get_feed(
            resolved_user,
            limit=limit,
            followed_athletes=followed_athletes,
        )
        items = [
            FeedItem(post=_serialize_post(entry.post), reason=entry.reason, score=entry.score)
            for entry in entries
        ]
        preferred_sport = _get_engagement_store(request).preferred_sport(resolved_user)
        return FeedResponse(
            user_id=resolved_user,
            items=items,
            source=source,
            followed_club_ids=followed_club_ids,
            preferred_sport=preferred_sport,
        )

    @app.get("/v1/posts/{post_id}/comments", response_model=CommentListResponse, tags=["engagement"])
    def list_comments(request: Request, post_id: str) -> CommentListResponse:
        """Lists match-day debate comments for a post ordered oldest first."""
        if not _get_club_store(request).has_post(post_id):
            raise HTTPException(status_code=404, detail=f"Post not found: {post_id}")
        rows = _get_engagement_store(request).list_comments(post_id)
        comments = [
            CommentResponse(
                comment_id=r.comment_id,
                post_id=r.post_id,
                author_id=r.author_id,
                body=r.body,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return CommentListResponse(post_id=post_id, comments=comments, total=len(comments))

    @app.post("/v1/posts/{post_id}/comments", response_model=CommentResponse, status_code=201, tags=["engagement"])
    def create_comment(request: Request, post_id: str, payload: CommentCreateRequest) -> CommentResponse:
        """Adds a comment to a victory-stat post and awards +5 Club XP."""
        if not _get_club_store(request).has_post(post_id):
            raise HTTPException(status_code=404, detail=f"Post not found: {post_id}")
        record = _get_engagement_store(request).add_comment(post_id, payload.author_id, payload.body)
        return CommentResponse(
            comment_id=record.comment_id,
            post_id=record.post_id,
            author_id=record.author_id,
            body=record.body,
            created_at=record.created_at,
        )

    @app.get("/v1/polls", response_model=PollListResponse, tags=["engagement"])
    def list_polls(
        request: Request,
        sport: SportType | None = Query(default=None),
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
    ) -> PollListResponse:
        """Lists match-day polls enriched with fixture teams, venue, dates, and lock status."""
        eng = _get_engagement_store(request)
        effective_sport = sport if sport is not None else (eng.preferred_sport(user_id) if user_id else None)
        polls = [_serialize_poll(p) for p in _get_poll_store(request).list_polls(sport=effective_sport, user_id=user_id)]
        return PollListResponse(polls=polls, total=len(polls))

    @app.post("/v1/polls/cleanup", response_model=PollCleanupResponse, tags=["engagement"])
    def cleanup_expired_polls(request: Request) -> PollCleanupResponse:
        """Purges raw per-voter rows 24h after match end while keeping summaries and Zing Coins."""
        polls_purged, vote_rows_deleted = _get_poll_store(request).purge_expired_votes()
        return PollCleanupResponse(polls_purged=polls_purged, vote_rows_deleted=vote_rows_deleted)

    @app.post("/v1/polls/{poll_id}/vote", response_model=PollVoteResponse, tags=["engagement"])
    def vote_poll(request: Request, poll_id: str, payload: PollVoteRequest) -> PollVoteResponse:
        """Records a single idempotent vote while open (409 after toss/full-time)."""
        try:
            snap, already_voted = _get_poll_store(request).vote_poll(
                poll_id, payload.user_id, payload.option_index
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Poll not found: {poll_id}") from exc
        except IndexError as exc:
            raise HTTPException(status_code=400, detail="Invalid poll option index.") from exc
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return PollVoteResponse(
            poll=_serialize_poll(snap),
            already_voted=already_voted,
            xp_awarded=0 if already_voted else COINS_PER_POLL_VOTE,
        )

    @app.get("/v1/leaderboard", response_model=LeaderboardResponse, tags=["engagement"])
    def get_leaderboard(
        request: Request,
        sport: SportType | None = Query(default=None),
        limit: int = Query(default=10, ge=1, le=50),
    ) -> LeaderboardResponse:
        """Returns Top Fans ranked by live Zing Coins and streak."""
        post_stats = _get_club_store(request).post_stats_by_author(sport=sport)
        vote_counts = _get_poll_store(request).user_vote_counts()
        rows = _get_engagement_store(request).build_leaderboard(
            post_stats, sport=sport, limit=limit, durable_vote_counts=vote_counts
        )
        entries = [
            LeaderboardEntryResponse(
                rank=r.rank,
                user_id=r.user_id,
                preferred_sport=r.preferred_sport,
                xp=r.xp,
                streak_days=r.streak_days,
                posts_count=r.posts_count,
                votes_count=r.votes_count,
                comments_count=r.comments_count,
                badge=r.badge,
            )
            for r in rows
        ]
        return LeaderboardResponse(entries=entries, sport_filter=sport)

    @app.post("/v1/posts/{post_id}/view", response_model=ViewPostResponse, tags=["engagement"])
    def record_post_view(request: Request, post_id: str, payload: ViewPostRequest) -> ViewPostResponse:
        """Records a deduplicated non-author view feeding the Zing Coins sqrt curve."""
        author_id = _get_club_store(request).get_post_author(post_id)
        if author_id is None:
            raise HTTPException(status_code=404, detail=f"Post not found: {post_id}")
        unique_views, counted = _get_engagement_store(request).record_unique_view(
            post_id, payload.viewer_id, author_id
        )
        return ViewPostResponse(post_id=post_id, unique_views=unique_views, counted=counted)

    @app.get("/v1/profile/{user_id}", response_model=ProfileWalletResponse, tags=["engagement"])
    def get_profile_wallet(request: Request, user_id: str) -> ProfileWalletResponse:
        """Returns the fan's Zing Coins balance, earning breakdown, and merch reward tiers."""
        resolved_user = user_id.strip()
        if not resolved_user:
            raise HTTPException(status_code=400, detail="user_id must not be blank.")
        author_posts = _get_club_store(request).posts_by_author(resolved_user)
        vote_counts = _get_poll_store(request).user_vote_counts()
        wallet = _get_engagement_store(request).compute_profile_wallet(
            resolved_user, author_posts, durable_vote_counts=vote_counts
        )
        tiers = [
            RewardTierStatus(
                coins_required=target,
                label=label,
                unlocked=wallet.arena_coins >= target,
            )
            for target, label in REWARD_TIERS
        ]
        return ProfileWalletResponse(
            user_id=wallet.user_id,
            preferred_sport=wallet.preferred_sport,
            arena_coins=wallet.arena_coins,
            badge=wallet.badge,
            unique_views_received=wallet.unique_views_received,
            view_coins=wallet.view_coins,
            like_coins=wallet.like_coins,
            post_coins=wallet.post_coins,
            poll_coins=wallet.poll_coins,
            comment_coins=wallet.comment_coins,
            posts_count=wallet.posts_count,
            votes_count=wallet.votes_count,
            comments_count=wallet.comments_count,
            next_reward_name=wallet.next_reward_name,
            next_reward_target=wallet.next_reward_target,
            next_reward_remaining=wallet.next_reward_remaining,
            tiers=tiers,
        )

    @app.get("/v1/stories", response_model=StoryListResponse, tags=["stories"])
    def list_stories(
        request: Request,
        sport: SportType | None = Query(default=None),
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
    ) -> StoryListResponse:
        """Lists active 24-hour match stories (expired entries pruned automatically)."""
        eng = _get_engagement_store(request)
        effective_sport = sport if sport is not None else (eng.preferred_sport(user_id) if user_id else None)
        snaps = eng.list_active_stories(sport=effective_sport, user_id=user_id)
        stories = [
            StoryResponse(
                story_id=s.story_id,
                author_id=s.author_id,
                club_id=s.club_id,
                sport=s.sport,
                caption=s.caption,
                media_type=s.media_type,
                media_url=s.media_url,
                created_at=s.created_at,
                expires_at=s.expires_at,
                hours_left=s.hours_left,
                reactions=s.reactions,
                user_reactions=list(s.user_reactions),
            )
            for s in snaps
        ]
        return StoryListResponse(stories=stories, total=len(stories))

    @app.post("/v1/stories", response_model=StoryResponse, status_code=201, tags=["stories"])
    def create_story(request: Request, payload: StoryCreateRequest) -> StoryResponse:
        """Posts a new 24-hour match story."""
        club = _get_club_store(request).get_club(payload.club_id)
        if club is None:
            raise HTTPException(status_code=404, detail=f"Club not found: {payload.club_id}")
        if club.sport != payload.sport:
            raise HTTPException(status_code=400, detail=f"Club '{payload.club_id}' belongs to '{club.sport}'.")
        s = _get_engagement_store(request).add_story(
            author_id=payload.author_id,
            club_id=payload.club_id,
            sport=payload.sport,
            caption=payload.caption,
            media_type=payload.media_type,
            media_url=payload.media_url,
        )
        return StoryResponse(
            story_id=s.story_id,
            author_id=s.author_id,
            club_id=s.club_id,
            sport=s.sport,
            caption=s.caption,
            media_type=s.media_type,
            media_url=s.media_url,
            created_at=s.created_at,
            expires_at=s.expires_at,
            hours_left=s.hours_left,
            reactions=s.reactions,
        )

    @app.post("/v1/stories/{story_id}/react", response_model=StoryResponse, tags=["stories"])
    def react_story(request: Request, story_id: str, payload: StoryReactionRequest) -> StoryResponse:
        """Adds an emoji reaction to an active 24-hour story."""
        try:
            s = _get_engagement_store(request).react_story(
                story_id, payload.reaction, user_id=payload.user_id
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Story not found or expired: {story_id}") from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return StoryResponse(
            story_id=s.story_id,
            author_id=s.author_id,
            club_id=s.club_id,
            sport=s.sport,
            caption=s.caption,
            media_type=s.media_type,
            media_url=s.media_url,
            created_at=s.created_at,
            expires_at=s.expires_at,
            hours_left=s.hours_left,
            reactions=s.reactions,
            user_reactions=list(s.user_reactions),
        )

    def _serialize_squad(room: SquadRoomSnapshot) -> SquadRoomResponse:
        return SquadRoomResponse(
            room_id=room.room_id,
            name=room.name,
            sport=room.sport,
            owner_id=room.owner_id,
            host_type=room.host_type,
            invite_code=room.invite_code,
            invite_path=f"/?squad={room.invite_code}",
            youtube_url=room.youtube_url,
            member_count=room.member_count,
            joined=room.joined,
            created_at=room.created_at,
        )

    @app.get("/v1/squads", response_model=SquadListResponse, tags=["squads"])
    def list_squads(
        request: Request,
        sport: SportType | None = Query(default=None),
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
    ) -> SquadListResponse:
        """Lists private and creator-hosted Squad Rooms."""
        eng = _get_engagement_store(request)
        effective_sport = sport if sport is not None else (eng.preferred_sport(user_id) if user_id else None)
        rooms = _get_poll_store(request).list_squads(sport=effective_sport, user_id=user_id)
        return SquadListResponse(squads=[_serialize_squad(r) for r in rooms], total=len(rooms))

    @app.post("/v1/squads", response_model=SquadRoomResponse, status_code=201, tags=["squads"])
    def create_squad(request: Request, payload: SquadCreateRequest) -> SquadRoomResponse:
        """Creates a new 1-link private or creator-hosted Squad Room."""
        room = _get_poll_store(request).create_squad(
            name=payload.name,
            sport=payload.sport,
            owner_id=payload.owner_id,
            host_type=payload.host_type,
            youtube_url=payload.youtube_url,
        )
        return _serialize_squad(room)

    @app.post("/v1/squads/join", response_model=SquadRoomResponse, tags=["squads"])
    def join_squad(request: Request, payload: SquadJoinRequest) -> SquadRoomResponse:
        """Joins a Squad Room using its 6-character invite code (idempotent)."""
        try:
            room = _get_poll_store(request).join_squad(payload.invite_code, payload.user_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Squad invite code not found: {payload.invite_code}") from exc
        return _serialize_squad(room)

    @app.get("/v1/squads/{room_id}/receipt", response_model=SquadReceiptResponse, tags=["squads"])
    def get_squad_receipt(request: Request, room_id: str) -> SquadReceiptResponse:
        """Returns the shareable bragging-rights Receipt card for a Squad Room."""
        try:
            r = _get_poll_store(request).get_squad_receipt(room_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Squad room not found: {room_id}") from exc
        return SquadReceiptResponse(
            room_id=r.room_id,
            room_name=r.room_name,
            invite_code=r.invite_code,
            sport=r.sport,
            match_label=r.match_label,
            total_members=r.total_members,
            top_caller=r.top_caller,
            accuracy_pct=r.accuracy_pct,
            headline=r.headline,
            share_text=r.share_text,
        )

    @app.get("/brand/logo.jpg", include_in_schema=False)
    def brand_logo() -> FileResponse:
        """Serves the ZingSquad logo mark for the web preview navbar."""
        logo_path = Path(__file__).resolve().parents[4] / "docs" / "assets" / "app-icon.jpg"
        if not logo_path.exists():
            raise HTTPException(status_code=404, detail="Logo asset not found.")
        return FileResponse(logo_path, media_type="image/jpeg")

    @app.get("/app", response_class=HTMLResponse, include_in_schema=False)
    def web_app() -> HTMLResponse:
        """Serves the interactive ZingSquad web preview UI."""
        return HTMLResponse(content=ZINGSQUAD_HTML)

    @app.get("/", include_in_schema=False)
    def root(
        request: Request,
        user_id: str | None = Query(default=None, min_length=1, max_length=128),
        userid: str | None = Query(default=None, min_length=1, max_length=128),
        limit: int = Query(default=cfg.default_limit, ge=1, le=cfg.max_limit),
    ):
        """Serves the ZingSquad web UI for browsers, or legacy recommendations JSON for API callers."""
        accept = request.headers.get("accept", "")
        if not user_id and not userid and "text/html" in accept:
            return HTMLResponse(content=ZINGSQUAD_HTML)
        return get_recommendations(request=request, user_id=user_id, userid=userid, limit=limit)

    return app


app = create_app()
