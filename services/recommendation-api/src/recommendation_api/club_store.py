"""Bounded, thread-safe in-memory store for ZingSquad fan clubs and victory-stat posts."""

from __future__ import annotations

import threading
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable, Literal

SportType = Literal["cricket", "football"]
MediaType = Literal["none", "image", "video_link"]
StatValue = int | float | str | bool
FeedReason = Literal["followed_club", "followed_athlete", "trending"]

DEFAULT_MAX_POSTS = 5000
DEFAULT_MAX_USERS = 5000
DEFAULT_MAX_FOLLOWS_PER_USER = 100
MAX_FEED_LIMIT = 50
_FOLLOWED_CLUB_BOOST = 100
_FOLLOWED_ATHLETE_BOOST = 40
_LIKES_SCORE_CAP = 100


@dataclass(frozen=True)
class ClubRecord:
    """Immutable metadata for an ZingSquad fan club.

    Attributes:
        club_id: Stable slug identifier (e.g. ``cricket_mumbai_strikers``).
        name: Display name of the fan club.
        sport: Primary sport (``cricket`` or ``football``).
        city: Home city label for discovery.
        tagline: Short community description.
        athlete_ids: Associated trademark-free athlete identifiers.
        base_followers: Seeded baseline follower count before live follows.
    """

    club_id: str
    name: str
    sport: SportType
    city: str
    tagline: str
    athlete_ids: tuple[str, ...]
    base_followers: int = 0


@dataclass
class PostRecord:
    """Mutable victory-stat post record stored inside :class:`ClubStore`.

    Attributes:
        post_id: Unique server-assigned post identifier.
        author_id: Fan or creator identifier.
        club_id: Target fan club identifier.
        sport: Sport matching the target club.
        headline: Short victory-stat or match moment headline.
        stats: Bounded mapping of scalar stat labels to values.
        tags: Normalized discovery tags (may include athlete IDs).
        created_at: UTC ISO-8601 timestamp string.
        created_seq: Monotonic sequence number for deterministic recency ordering.
        likes: Mutable engagement like count.
    """

    post_id: str
    author_id: str
    club_id: str
    sport: SportType
    headline: str
    stats: dict[str, StatValue]
    tags: tuple[str, ...]
    created_at: str
    created_seq: int
    likes: int = 0
    liked_by: set[str] = field(default_factory=set)
    media_type: MediaType = "none"
    media_url: str | None = None
    media_caption: str | None = None
    media_duration_seconds: int | None = None


@dataclass(frozen=True)
class ClubSnapshot:
    """Point-in-time read view of a fan club with live counts."""

    club_id: str
    name: str
    sport: SportType
    city: str
    tagline: str
    athlete_ids: tuple[str, ...]
    follower_count: int
    post_count: int


@dataclass(frozen=True)
class PostSnapshot:
    """Point-in-time immutable read view of a victory-stat post."""

    post_id: str
    author_id: str
    club_id: str
    sport: SportType
    headline: str
    stats: dict[str, StatValue] = field(default_factory=dict)
    tags: tuple[str, ...] = ()
    likes: int = 0
    created_at: str = ""
    media_type: MediaType = "none"
    media_url: str | None = None
    media_caption: str | None = None
    media_duration_seconds: int | None = None


@dataclass(frozen=True)
class FeedEntry:
    """Ranked feed item paired with its personalization reason and score."""

    post: PostSnapshot
    reason: FeedReason
    score: int


def _utc_now_iso() -> str:
    """Returns the current UTC time formatted as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _to_post_snapshot(record: PostRecord) -> PostSnapshot:
    return PostSnapshot(
        post_id=record.post_id,
        author_id=record.author_id,
        club_id=record.club_id,
        sport=record.sport,
        headline=record.headline,
        stats=dict(record.stats),
        tags=record.tags,
        likes=record.likes,
        created_at=record.created_at,
        media_type=record.media_type,
        media_url=record.media_url,
        media_caption=record.media_caption,
        media_duration_seconds=record.media_duration_seconds,
    )


class ClubStore:
    """Thread-safe, memory-bounded store for fan clubs, follows, and posts.

    Posts are stored in an insertion-ordered :class:`collections.OrderedDict`
    with strict FIFO eviction once ``max_posts`` is reached. User follow sets
    are similarly bounded at ``max_users`` (LRU eviction) so heap usage stays
    constant under sustained traffic.
    """

    def __init__(
        self,
        clubs: Iterable[ClubRecord],
        *,
        max_posts: int = DEFAULT_MAX_POSTS,
        max_users: int = DEFAULT_MAX_USERS,
        max_follows_per_user: int = DEFAULT_MAX_FOLLOWS_PER_USER,
    ) -> None:
        """Initializes the store with seeded clubs and strict memory bounds.

        Args:
            clubs: Seeded fan club metadata definitions.
            max_posts: Maximum number of posts retained before FIFO eviction.
            max_users: Maximum number of distinct users tracked for follows.
            max_follows_per_user: Maximum clubs a single user can follow.
        """
        if max_posts < 1:
            raise ValueError("max_posts must be >= 1.")
        if max_users < 1:
            raise ValueError("max_users must be >= 1.")
        if max_follows_per_user < 1:
            raise ValueError("max_follows_per_user must be >= 1.")

        self._lock = threading.RLock()
        self._max_posts = max_posts
        self._max_users = max_users
        self._max_follows_per_user = max_follows_per_user

        self._clubs: dict[str, ClubRecord] = {c.club_id: c for c in clubs}
        self._club_live_followers: dict[str, int] = {cid: 0 for cid in self._clubs}
        self._club_post_ids: dict[str, deque[str]] = {cid: deque() for cid in self._clubs}
        self._posts: OrderedDict[str, PostRecord] = OrderedDict()
        self._user_clubs: OrderedDict[str, set[str]] = OrderedDict()
        self._post_seq = 0

    @property
    def club_count(self) -> int:
        """Returns the total number of registered fan clubs."""
        with self._lock:
            return len(self._clubs)

    @property
    def post_count(self) -> int:
        """Returns the current number of retained victory-stat posts."""
        with self._lock:
            return len(self._posts)

    @property
    def max_posts(self) -> int:
        """Returns the configured FIFO retention cap for posts."""
        return self._max_posts

    def list_clubs(self, sport: SportType | None = None) -> list[ClubSnapshot]:
        """Lists fan clubs ordered by follower count descending, then club ID.

        Args:
            sport: Optional filter (``cricket`` or ``football``).

        Returns:
            List of club snapshots with live follower and post counts.
        """
        with self._lock:
            snapshots: list[ClubSnapshot] = []
            for club in self._clubs.values():
                if sport is not None and club.sport != sport:
                    continue
                snapshots.append(
                    ClubSnapshot(
                        club_id=club.club_id,
                        name=club.name,
                        sport=club.sport,
                        city=club.city,
                        tagline=club.tagline,
                        athlete_ids=club.athlete_ids,
                        follower_count=club.base_followers + self._club_live_followers[club.club_id],
                        post_count=len(self._club_post_ids[club.club_id]),
                    )
                )
            snapshots.sort(key=lambda c: (-c.follower_count, c.club_id))
            return snapshots

    def get_club(self, club_id: str) -> ClubRecord | None:
        """Returns club metadata for ``club_id`` or ``None`` if absent."""
        with self._lock:
            return self._clubs.get(club_id)

    def has_post(self, post_id: str) -> bool:
        """Returns ``True`` if ``post_id`` is currently retained in the store."""
        with self._lock:
            return post_id in self._posts

    def get_post_author(self, post_id: str) -> str | None:
        """Returns the author ID for ``post_id`` or ``None`` if absent."""
        with self._lock:
            post = self._posts.get(post_id)
            return post.author_id if post is not None else None

    def posts_by_author(self, author_id: str) -> list[tuple[str, int]]:
        """Returns ``(post_id, likes)`` tuples authored by ``author_id``."""
        with self._lock:
            return [
                (post.post_id, post.likes)
                for post in self._posts.values()
                if post.author_id == author_id
            ]

    def post_stats_by_author(self, sport: SportType | None = None) -> dict[str, tuple[int, int]]:
        """Aggregates ``(post_count, total_likes)`` per author for leaderboard XP."""
        with self._lock:
            totals: dict[str, tuple[int, int]] = {}
            for post in self._posts.values():
                if sport is not None and post.sport != sport:
                    continue
                prev_count, prev_likes = totals.get(post.author_id, (0, 0))
                totals[post.author_id] = (prev_count + 1, prev_likes + post.likes)
            return totals

    def create_post(
        self,
        *,
        author_id: str,
        club_id: str,
        sport: SportType,
        headline: str,
        stats: dict[str, StatValue] | None = None,
        tags: Iterable[str] = (),
        initial_likes: int = 0,
        created_at: str | None = None,
        media_type: MediaType = "none",
        media_url: str | None = None,
        media_caption: str | None = None,
        media_duration_seconds: int | None = None,
    ) -> PostSnapshot:
        """Creates a new victory-stat post, evicting oldest posts if at cap.

        Args:
            author_id: Non-empty fan or creator identifier.
            club_id: Existing fan club identifier.
            sport: Sport label matching the target club.
            headline: Match moment or victory-stat headline.
            stats: Optional bounded dict of scalar stat entries.
            tags: Optional iterable of normalized tags.
            initial_likes: Optional initial like count (used during seeding).
            created_at: Optional ISO-8601 timestamp override (used during seeding).

        Returns:
            Immutable snapshot of the created post.

        Raises:
            KeyError: If ``club_id`` does not exist.
            ValueError: If ``sport`` does not match the club's sport.
        """
        with self._lock:
            club = self._clubs.get(club_id)
            if club is None:
                raise KeyError(f"Unknown club_id: {club_id}")
            if club.sport != sport:
                raise ValueError(f"Club '{club_id}' belongs to sport '{club.sport}', not '{sport}'.")

            # Enforce strict FIFO eviction before inserting the new post.
            while len(self._posts) >= self._max_posts:
                evicted_id, evicted_post = self._posts.popitem(last=False)
                club_queue = self._club_post_ids.get(evicted_post.club_id)
                if club_queue and club_queue[0] == evicted_id:
                    club_queue.popleft()
                elif club_queue:
                    try:
                        club_queue.remove(evicted_id)
                    except ValueError:
                        pass

            self._post_seq += 1
            post_id = f"post_{self._post_seq:06d}"
            normalized_tags = tuple(dict.fromkeys(t.strip().lower() for t in tags if t and t.strip()))
            record = PostRecord(
                post_id=post_id,
                author_id=author_id,
                club_id=club_id,
                sport=sport,
                headline=headline,
                stats=dict(stats or {}),
                tags=normalized_tags,
                created_at=created_at or _utc_now_iso(),
                created_seq=self._post_seq,
                likes=max(0, initial_likes),
                media_type=media_type,
                media_url=media_url,
                media_caption=media_caption,
                media_duration_seconds=media_duration_seconds,
            )
            self._posts[post_id] = record
            self._club_post_ids[club_id].append(post_id)
            return _to_post_snapshot(record)

    def list_club_posts(self, club_id: str, limit: int = 20) -> list[PostSnapshot]:
        """Returns victory-stat posts for a club ordered newest first.

        Args:
            club_id: Existing fan club identifier.
            limit: Maximum number of posts to return (clamped to ``[1, 50]``).

        Returns:
            List of immutable post snapshots ordered newest first.

        Raises:
            KeyError: If ``club_id`` does not exist.
        """
        bounded_limit = max(1, min(limit, MAX_FEED_LIMIT))
        with self._lock:
            if club_id not in self._clubs:
                raise KeyError(f"Unknown club_id: {club_id}")
            queue = self._club_post_ids[club_id]
            result: list[PostSnapshot] = []
            for post_id in reversed(queue):
                record = self._posts.get(post_id)
                if record is not None:
                    result.append(_to_post_snapshot(record))
                    if len(result) >= bounded_limit:
                        break
            return result

    def like_post(self, post_id: str, user_id: str | None = None) -> tuple[int, bool]:
        """Toggles a like for ``user_id`` on ``post_id`` (tick/untick).

        When ``user_id`` is omitted, increments like count for backward compatibility.

        Returns:
            Tuple ``(updated_likes, is_liked)``.
        """
        with self._lock:
            record = self._posts.get(post_id)
            if record is None:
                raise KeyError(f"Unknown post_id: {post_id}")
            uid = user_id.strip() if user_id else None
            if uid:
                if uid in record.liked_by:
                    record.liked_by.remove(uid)
                    record.likes = max(0, record.likes - 1)
                    return record.likes, False
                record.liked_by.add(uid)
                record.likes += 1
                return record.likes, True
            record.likes += 1
            return record.likes, True

    def follow_club(self, user_id: str, club_id: str) -> tuple[int, bool, list[str]]:
        """Records a fan following a club and updates follower counts.

        Idempotent: repeated follows by the same user do not double-count.

        Args:
            user_id: Non-empty fan identifier.
            club_id: Existing fan club identifier.

        Returns:
            Tuple ``(follower_count, already_following, followed_club_ids)``.

        Raises:
            KeyError: If ``club_id`` does not exist.
            ValueError: If the user exceeds ``max_follows_per_user``.
        """
        with self._lock:
            club = self._clubs.get(club_id)
            if club is None:
                raise KeyError(f"Unknown club_id: {club_id}")

            existing = self._user_clubs.get(user_id)
            if existing is not None:
                self._user_clubs.move_to_end(user_id)
            else:
                if len(self._user_clubs) >= self._max_users:
                    _, evicted_clubs = self._user_clubs.popitem(last=False)
                    for evicted_cid in evicted_clubs:
                        if self._club_live_followers.get(evicted_cid, 0) > 0:
                            self._club_live_followers[evicted_cid] -= 1
                existing = set()
                self._user_clubs[user_id] = existing

            already_following = club_id in existing
            if not already_following:
                if len(existing) >= self._max_follows_per_user:
                    raise ValueError(f"User '{user_id}' reached follow limit ({self._max_follows_per_user}).")
                existing.add(club_id)
                self._club_live_followers[club_id] += 1

            total_followers = club.base_followers + self._club_live_followers[club_id]
            return total_followers, already_following, sorted(existing)

    def unfollow_club(self, user_id: str, club_id: str) -> tuple[int, bool, list[str]]:
        """Removes a club follow for ``user_id`` and updates follower counts.

        Idempotent: unfollowing a club the user does not follow is a safe no-op.

        Args:
            user_id: Non-empty fan identifier.
            club_id: Existing fan club identifier.

        Returns:
            Tuple ``(follower_count, was_following, followed_club_ids)``.

        Raises:
            KeyError: If ``club_id`` does not exist.
        """
        with self._lock:
            club = self._clubs.get(club_id)
            if club is None:
                raise KeyError(f"Unknown club_id: {club_id}")

            existing = self._user_clubs.get(user_id)
            was_following = False
            if existing is not None and club_id in existing:
                existing.remove(club_id)
                was_following = True
                if self._club_live_followers.get(club_id, 0) > 0:
                    self._club_live_followers[club_id] -= 1
                if not existing:
                    self._user_clubs.pop(user_id, None)
                    remaining: list[str] = []
                else:
                    self._user_clubs.move_to_end(user_id)
                    remaining = sorted(existing)
            else:
                remaining = sorted(existing) if existing else []

            total_followers = club.base_followers + self._club_live_followers[club_id]
            return total_followers, was_following, remaining

    def get_feed(
        self,
        user_id: str,
        limit: int = 20,
        *,
        followed_athletes: Iterable[str] = (),
    ) -> tuple[list[FeedEntry], Literal["personalized", "popular_fallback"], list[str]]:
        """Builds a deterministic personalized home feed for ``user_id``.

        Blends followed clubs, followed athletes, capped engagement likes, and
        monotonic recency sequence numbers.

        Args:
            user_id: Fan identifier.
            limit: Maximum number of feed items to return (clamped to ``[1, 50]``).
            followed_athletes: Optional extra athlete IDs from the recommender index.

        Returns:
            Tuple ``(entries, source, followed_club_ids)``.
        """
        bounded_limit = max(1, min(limit, MAX_FEED_LIMIT))
        with self._lock:
            followed_clubs = set(self._user_clubs.get(user_id, ()))
            athlete_set = {a.strip().lower() for a in followed_athletes if a and a.strip()}
            for cid in followed_clubs:
                club = self._clubs.get(cid)
                if club is not None:
                    athlete_set.update(a.lower() for a in club.athlete_ids)

            scored: list[tuple[tuple[int, int, str], FeedEntry]] = []
            any_personalized = False

            for record in self._posts.values():
                club_match = record.club_id in followed_clubs
                athlete_match = any(tag in athlete_set for tag in record.tags) if athlete_set else False
                score = min(record.likes, _LIKES_SCORE_CAP)
                reason: FeedReason = "trending"
                if club_match:
                    score += _FOLLOWED_CLUB_BOOST
                    reason = "followed_club"
                    any_personalized = True
                if athlete_match:
                    score += _FOLLOWED_ATHLETE_BOOST
                    if not club_match:
                        reason = "followed_athlete"
                    any_personalized = True

                entry = FeedEntry(post=_to_post_snapshot(record), reason=reason, score=score)
                scored.append(((-score, -record.created_seq, record.post_id), entry))

            scored.sort(key=lambda item: item[0])
            entries = [entry for _, entry in scored[:bounded_limit]]
            source: Literal["personalized", "popular_fallback"] = (
                "personalized" if any_personalized else "popular_fallback"
            )
            return entries, source, sorted(followed_clubs)


def build_default_club_store(
    *,
    max_posts: int = DEFAULT_MAX_POSTS,
    max_users: int = DEFAULT_MAX_USERS,
    max_follows_per_user: int = DEFAULT_MAX_FOLLOWS_PER_USER,
) -> ClubStore:
    """Constructs a seeded trademark-free Cricket + Football ZingSquad store.

    Args:
        max_posts: FIFO eviction cap for stored posts.
        max_users: LRU eviction cap for tracked user follow sets.
        max_follows_per_user: Per-user club follow cap.

    Returns:
        Ready-to-serve :class:`ClubStore` populated with sample clubs and posts.
    """
    clubs = (
        ClubRecord(
            club_id="cricket_mumbai_strikers",
            name="Mumbai Strikers Club",
            sport="cricket",
            city="Mumbai",
            tagline="Powerplay pressure, death-overs nerves, and loud coastal nights.",
            athlete_ids=("athlete_c01", "athlete_c02"),
            base_followers=1240,
        ),
        ClubRecord(
            club_id="cricket_bengaluru_blazers",
            name="Bengaluru Blazers Club",
            sport="cricket",
            city="Bengaluru",
            tagline="Big chases, bold batting cards, and garden-city fan debates.",
            athlete_ids=("athlete_c03", "athlete_c04"),
            base_followers=980,
        ),
        ClubRecord(
            club_id="cricket_chennai_waves",
            name="Chennai Waves Club",
            sport="cricket",
            city="Chennai",
            tagline="Spin traps, calm finishes, and tactical match threads.",
            athlete_ids=("athlete_c05", "athlete_c06"),
            base_followers=870,
        ),
        ClubRecord(
            club_id="football_london_reds",
            name="London Reds Club",
            sport="football",
            city="London",
            tagline="High-press transitions, stoppage-time winners, and terrace noise.",
            athlete_ids=("athlete_f01", "athlete_f02"),
            base_followers=1520,
        ),
        ClubRecord(
            club_id="football_madrid_whites",
            name="Madrid Whites Club",
            sport="football",
            city="Madrid",
            tagline="Clinical counterattacks, European nights, and post-match ratings.",
            athlete_ids=("athlete_f03", "athlete_f04"),
            base_followers=1410,
        ),
        ClubRecord(
            club_id="football_milan_blues",
            name="Milan Blues Club",
            sport="football",
            city="Milan",
            tagline="Compact blocks, wing-back overlaps, and derby stats breakdowns.",
            athlete_ids=("athlete_f05", "athlete_f06"),
            base_followers=1060,
        ),
    )

    store = ClubStore(
        clubs,
        max_posts=max_posts,
        max_users=max_users,
        max_follows_per_user=max_follows_per_user,
    )

    seed_posts: list[dict[str, object]] = [
        {
            "author_id": "fan_c001",
            "club_id": "cricket_mumbai_strikers",
            "sport": "cricket",
            "headline": "Last-over yorker spell seals a 6-run thriller under lights",
            "stats": {"wickets": 3, "economy": 6.2, "dots": 11, "top_speed_kph": 144.8},
            "tags": ["cricket", "death-overs", "athlete_c01"],
            "initial_likes": 48,
            "created_at": "2026-12-20T16:10:00Z",
            "media_type": "video_link",
            "media_caption": "Fan stand clip — East Upper Deck, 19.6 overs",
            "media_duration_seconds": 42,
        },
        {
            "author_id": "fan_c002",
            "club_id": "cricket_bengaluru_blazers",
            "sport": "cricket",
            "headline": "Unbeaten 88* chases down 194 with four balls to spare",
            "stats": {"runs": 88, "balls": 51, "strike_rate": 172.5, "sixes": 6},
            "tags": ["cricket", "chase", "athlete_c03"],
            "initial_likes": 62,
            "created_at": "2026-12-20T16:25:00Z",
            "media_type": "image",
            "media_caption": "Post-match scoreboard glow from Gate 4 stand",
        },
        {
            "author_id": "fan_c003",
            "club_id": "cricket_chennai_waves",
            "sport": "cricket",
            "headline": "Middle-overs spin choke holds opponents to 29 runs in 5 overs",
            "stats": {"overs": 4, "runs_conceded": 17, "wickets": 2, "turn_deg": 4.1},
            "tags": ["cricket", "spin", "athlete_c05"],
            "initial_likes": 31,
            "created_at": "2026-12-20T16:40:00Z",
            "media_type": "image",
            "media_caption": "Full-house yellow wall celebrating the double break",
        },
        {
            "author_id": "fan_f001",
            "club_id": "football_london_reds",
            "sport": "football",
            "headline": "92nd-minute curling strike completes the 3-2 home comeback",
            "stats": {"goals": 2, "shots_on_target": 4, "xg": 1.4, "distance_km": 11.2},
            "tags": ["football", "comeback", "athlete_f01"],
            "initial_likes": 74,
            "created_at": "2026-12-20T17:00:00Z",
            "media_type": "video_link",
            "media_caption": "Behind-the-goal fan reaction — 90+2' roar",
            "media_duration_seconds": 68,
        },
        {
            "author_id": "fan_f002",
            "club_id": "football_madrid_whites",
            "sport": "football",
            "headline": "Lightning 9-second counter sets up the decisive away opener",
            "stats": {"assists": 2, "key_passes": 5, "pass_acc_pct": 91.4, "sprint_kph": 34.6},
            "tags": ["football", "counterattack", "athlete_f03"],
            "initial_likes": 55,
            "created_at": "2026-12-20T17:15:00Z",
            "media_type": "image",
            "media_caption": "Away end choreography before kickoff",
        },
        {
            "author_id": "fan_f003",
            "club_id": "football_milan_blues",
            "sport": "football",
            "headline": "Back three locks down a clean sheet with zero big chances conceded",
            "stats": {"clean_sheet": True, "tackles_won": 7, "interceptions": 6, "xga": 0.42},
            "tags": ["football", "clean-sheet", "athlete_f05"],
            "initial_likes": 29,
            "created_at": "2026-12-20T17:30:00Z",
        },
        {
            "author_id": "fan_c004",
            "club_id": "cricket_mumbai_strikers",
            "sport": "cricket",
            "headline": "Opening stand blasts 68 in the powerplay to flip net run rate",
            "stats": {"powerplay_runs": 68, "fours": 9, "sixes": 3, "run_rate": 11.33},
            "tags": ["cricket", "powerplay", "athlete_c02"],
            "initial_likes": 41,
            "created_at": "2026-12-20T17:45:00Z",
        },
        {
            "author_id": "fan_f004",
            "club_id": "football_london_reds",
            "sport": "football",
            "headline": "High press forces 12 final-third turnovers in dominant first half",
            "stats": {"ppda": 6.4, "turnovers_forced": 12, "possession_pct": 63.0},
            "tags": ["football", "high-press", "athlete_f02"],
            "initial_likes": 36,
            "created_at": "2026-12-20T18:00:00Z",
        },
    ]

    for item in seed_posts:
        store.create_post(
            author_id=str(item["author_id"]),
            club_id=str(item["club_id"]),
            sport=item["sport"],  # type: ignore[arg-type]
            headline=str(item["headline"]),
            stats=dict(item["stats"]),  # type: ignore[arg-type]
            tags=list(item["tags"]),  # type: ignore[arg-type]
            initial_likes=int(item["initial_likes"]),  # type: ignore[arg-type]
            created_at=str(item["created_at"]),
            media_type=item.get("media_type", "none"),  # type: ignore[arg-type]
            media_caption=item.get("media_caption"),  # type: ignore[arg-type]
            media_duration_seconds=item.get("media_duration_seconds"),  # type: ignore[arg-type]
        )

    return store
