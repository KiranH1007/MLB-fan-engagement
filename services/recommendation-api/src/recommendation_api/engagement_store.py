"""Bounded in-memory engagement store for ZingSquad comments, polls, and leaderboard XP."""

from __future__ import annotations

import math
import threading
from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal

SportType = Literal["cricket", "football"]

MAX_COMMENTS_PER_POST = 100
MAX_POLL_VOTES_PER_USER = 500
MAX_TRACKED_VIEWS_PER_POST = 1000
MAX_STORIES = 500
STORY_TTL = timedelta(hours=24)
STORY_REACTIONS: tuple[str, ...] = ("fire", "trophy", "clap", "zing")
COINS_PER_POST = 20
COINS_PER_LIKE_RECEIVED = 2
COINS_PER_LIKE_POST_CAP = 100
COINS_VIEW_SQRT_WEIGHT = 10
COINS_PER_POLL_VOTE = 10
COINS_PER_COMMENT = 5

# Keep legacy aliases pointing at the new Zing Coins constants.
XP_PER_POST = COINS_PER_POST
XP_PER_LIKE_RECEIVED = COINS_PER_LIKE_RECEIVED
XP_PER_POLL_VOTE = COINS_PER_POLL_VOTE
XP_PER_COMMENT = COINS_PER_COMMENT

REWARD_TIERS: tuple[tuple[int, str], ...] = (
    (250, "Digital Club Crest"),
    (1000, "15% Merch Voucher"),
    (2500, "Match-Day Pass / Jersey Draw"),
)

DEFAULT_USER_SPORTS: dict[str, SportType] = {
    "fan_cricket": "cricket",
    "fan_football": "football",
}


@dataclass(frozen=True)
class CommentRecord:
    """Immutable post comment entry."""

    comment_id: str
    post_id: str
    author_id: str
    body: str
    created_at: str


@dataclass(frozen=True)
class PollRecord:
    """Match-day poll or prediction definition."""

    poll_id: str
    club_id: str
    sport: SportType
    question: str
    options: tuple[str, ...]
    closes_label: str


@dataclass(frozen=True)
class PollSnapshot:
    """Point-in-time read view of a poll with aggregated option counts."""

    poll_id: str
    club_id: str
    sport: SportType
    question: str
    options: tuple[str, ...]
    counts: tuple[int, ...]
    total_votes: int
    closes_label: str
    user_vote: int | None


@dataclass(frozen=True)
class LeaderboardEntry:
    """Ranked fan profile combining participation signals into Club XP."""

    rank: int
    user_id: str
    preferred_sport: SportType | None
    xp: int
    streak_days: int
    posts_count: int
    votes_count: int
    comments_count: int
    badge: str


@dataclass(frozen=True)
class StorySnapshot:
    """Active 24-hour match story with remaining time and reaction totals."""

    story_id: str
    author_id: str
    club_id: str
    sport: SportType
    caption: str
    media_type: Literal["none", "image", "video_link"]
    media_url: str | None
    created_at: str
    expires_at: str
    hours_left: int
    reactions: dict[str, int]
    user_reactions: tuple[str, ...] = ()


def _parse_iso_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class ProfileWallet:
    """Computed Zing Coins balance and reward breakdown for a fan profile."""

    user_id: str
    preferred_sport: SportType | None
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


def compute_view_coins(unique_views: int) -> int:
    """Applies diminishing-returns sqrt curve to discourage view-farm inflation.

    Examples: 1 view -> 10, 4 views -> 20, 25 views -> 50, 100 views -> 100.
    """
    if unique_views <= 0:
        return 0
    return int(math.floor(COINS_VIEW_SQRT_WEIGHT * math.sqrt(unique_views)))


def _badge_for_xp(coins: int) -> str:
    if coins >= 250:
        return "Captain"
    if coins >= 100:
        return "Superfan"
    return "Rookie"


def _next_reward(coins: int) -> tuple[str, int, int]:
    for target, name in REWARD_TIERS:
        if coins < target:
            return name, target, target - coins
    top_target, top_name = REWARD_TIERS[-1]
    return top_name, top_target, 0


class EngagementStore:
    """Thread-safe, bounded store for comments, match-day polls, and fan XP.

    Keeps the daily habit loop (predict -> debate -> share -> rank) functional
    without requiring an external database during local dev and pilots.
    """

    def __init__(self, polls: tuple[PollRecord, ...]) -> None:
        self._lock = threading.RLock()
        self._comment_seq = 0
        self._comments: OrderedDict[str, deque[CommentRecord]] = OrderedDict()
        self._polls: dict[str, PollRecord] = {p.poll_id: p for p in polls}
        # poll_id -> option_index -> count
        self._poll_counts: dict[str, list[int]] = {
            p.poll_id: [0] * len(p.options) for p in polls
        }
        # poll_id -> user_id -> option_index
        self._poll_votes: dict[str, dict[str, int]] = {p.poll_id: {} for p in polls}
        self._user_vote_counts: dict[str, int] = {}
        self._user_comment_counts: dict[str, int] = {}
        # post_id -> set of unique viewer_ids (bounded per post)
        self._post_viewers: dict[str, set[str]] = {}
        self._story_seq = 0
        self._stories: OrderedDict[str, dict[str, object]] = OrderedDict()
        self._user_streaks: dict[str, int] = {
            "fan_c001": 9,
            "fan_f001": 7,
            "fan_c002": 5,
            "fan_cricket": 4,
            "fan_football": 3,
            "demo_user": 2,
        }

    def preferred_sport(self, user_id: str) -> SportType | None:
        """Returns the seeded default sport preference for known demo profiles."""
        return DEFAULT_USER_SPORTS.get(user_id.strip())

    def add_comment(self, post_id: str, author_id: str, body: str) -> CommentRecord:
        """Appends a bounded comment to ``post_id`` and awards comment XP."""
        with self._lock:
            self._comment_seq += 1
            record = CommentRecord(
                comment_id=f"cmt_{self._comment_seq:06d}",
                post_id=post_id,
                author_id=author_id,
                body=body,
                created_at=_utc_now_iso(),
            )
            bucket = self._comments.get(post_id)
            if bucket is None:
                bucket = deque(maxlen=MAX_COMMENTS_PER_POST)
                self._comments[post_id] = bucket
            bucket.append(record)
            self._user_comment_counts[author_id] = self._user_comment_counts.get(author_id, 0) + 1
            return record

    def list_comments(self, post_id: str) -> list[CommentRecord]:
        """Returns comments for ``post_id`` ordered oldest-first."""
        with self._lock:
            return list(self._comments.get(post_id, ()))

    def list_polls(self, sport: SportType | None = None, user_id: str | None = None) -> list[PollSnapshot]:
        """Returns active match-day polls with aggregated counts and caller vote."""
        with self._lock:
            items: list[PollSnapshot] = []
            uid = user_id.strip() if user_id else None
            for poll in self._polls.values():
                if sport is not None and poll.sport != sport:
                    continue
                counts = tuple(self._poll_counts[poll.poll_id])
                user_vote = self._poll_votes[poll.poll_id].get(uid) if uid else None
                items.append(
                    PollSnapshot(
                        poll_id=poll.poll_id,
                        club_id=poll.club_id,
                        sport=poll.sport,
                        question=poll.question,
                        options=poll.options,
                        counts=counts,
                        total_votes=sum(counts),
                        closes_label=poll.closes_label,
                        user_vote=user_vote,
                    )
                )
            return items

    def vote_poll(self, poll_id: str, user_id: str, option_index: int) -> tuple[PollSnapshot, bool]:
        """Records a single idempotent vote per ``(poll_id, user_id)``.

        Returns:
            Tuple ``(snapshot, already_voted)``.

        Raises:
            KeyError: If ``poll_id`` does not exist.
            IndexError: If ``option_index`` is out of bounds.
        """
        with self._lock:
            poll = self._polls.get(poll_id)
            if poll is None:
                raise KeyError(poll_id)
            if option_index < 0 or option_index >= len(poll.options):
                raise IndexError(option_index)

            votes_for_poll = self._poll_votes[poll_id]
            existing = votes_for_poll.get(user_id)
            already_voted = existing is not None
            if not already_voted:
                if len(votes_for_poll) < MAX_POLL_VOTES_PER_USER:
                    votes_for_poll[user_id] = option_index
                    self._poll_counts[poll_id][option_index] += 1
                    self._user_vote_counts[user_id] = self._user_vote_counts.get(user_id, 0) + 1
                    self._user_streaks[user_id] = max(1, self._user_streaks.get(user_id, 0))
            counts = tuple(self._poll_counts[poll_id])
            snapshot = PollSnapshot(
                poll_id=poll.poll_id,
                club_id=poll.club_id,
                sport=poll.sport,
                question=poll.question,
                options=poll.options,
                counts=counts,
                total_votes=sum(counts),
                closes_label=poll.closes_label,
                user_vote=votes_for_poll.get(user_id),
            )
            return snapshot, already_voted

    def add_story(
        self,
        *,
        author_id: str,
        club_id: str,
        sport: SportType,
        caption: str,
        media_type: Literal["none", "image", "video_link"] = "none",
        media_url: str | None = None,
        created_at: datetime | None = None,
    ) -> StorySnapshot:
        """Creates a 24-hour story with FIFO bounding at ``MAX_STORIES``."""
        now_dt = created_at or datetime.now(timezone.utc)
        expires_dt = now_dt + STORY_TTL
        with self._lock:
            while len(self._stories) >= MAX_STORIES:
                self._stories.popitem(last=False)
            self._story_seq += 1
            sid = f"story_{self._story_seq:06d}"
            entry: dict[str, object] = {
                "story_id": sid,
                "author_id": author_id,
                "club_id": club_id,
                "sport": sport,
                "caption": caption,
                "media_type": media_type,
                "media_url": media_url,
                "created_at": now_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                "expires_at": expires_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                "reactions": {r: 0 for r in STORY_REACTIONS},
                "user_reactions": {},
            }
            self._stories[sid] = entry
            return self._to_story_snapshot(entry, datetime.now(timezone.utc))

    @staticmethod
    def _to_story_snapshot(
        entry: dict[str, object],
        now_dt: datetime,
        user_id: str | None = None,
    ) -> StorySnapshot:
        exp_dt = _parse_iso_dt(str(entry["expires_at"]))
        hours_left = max(1, int((exp_dt - now_dt).total_seconds() // 3600) + 1)
        by_user: dict[str, set[str]] = entry.get("user_reactions", {})  # type: ignore[assignment]
        active = tuple(sorted(by_user.get(user_id, set()))) if user_id else ()
        return StorySnapshot(
            story_id=str(entry["story_id"]),
            author_id=str(entry["author_id"]),
            club_id=str(entry["club_id"]),
            sport=entry["sport"],  # type: ignore[arg-type]
            caption=str(entry["caption"]),
            media_type=entry["media_type"],  # type: ignore[arg-type]
            media_url=entry["media_url"],  # type: ignore[arg-type]
            created_at=str(entry["created_at"]),
            expires_at=str(entry["expires_at"]),
            hours_left=hours_left,
            reactions=dict(entry["reactions"]),  # type: ignore[arg-type]
            user_reactions=active,
        )

    def list_active_stories(
        self,
        sport: SportType | None = None,
        now: datetime | None = None,
        user_id: str | None = None,
    ) -> list[StorySnapshot]:
        """Returns unexpired 24-hour stories (newest first), pruning expired entries."""
        ref_now = now or datetime.now(timezone.utc)
        uid = user_id.strip() if user_id else None
        with self._lock:
            expired = [
                sid for sid, item in self._stories.items()
                if _parse_iso_dt(str(item["expires_at"])) <= ref_now
            ]
            for sid in expired:
                self._stories.pop(sid, None)
            result: list[StorySnapshot] = []
            for item in reversed(self._stories.values()):
                if sport is not None and item["sport"] != sport:
                    continue
                result.append(self._to_story_snapshot(item, ref_now, user_id=uid))
            return result

    def react_story(self, story_id: str, reaction: str, user_id: str | None = None) -> StorySnapshot:
        """Toggles a reaction emoji for ``user_id`` on an active story (tick/untick).

        When ``user_id`` is omitted, falls back to a simple increment for legacy callers.

        Raises:
            KeyError: If ``story_id`` does not exist or has expired.
            ValueError: If ``reaction`` is unsupported.
        """
        if reaction not in STORY_REACTIONS:
            raise ValueError(f"Unsupported reaction: {reaction}")
        ref_now = datetime.now(timezone.utc)
        uid = user_id.strip() if user_id else None
        with self._lock:
            entry = self._stories.get(story_id)
            if entry is None or _parse_iso_dt(str(entry["expires_at"])) <= ref_now:
                self._stories.pop(story_id, None)
                raise KeyError(story_id)
            reactions: dict[str, int] = entry["reactions"]  # type: ignore[assignment]
            if uid:
                by_user: dict[str, set[str]] = entry.setdefault("user_reactions", {})  # type: ignore[assignment]
                user_set = by_user.setdefault(uid, set())
                if reaction in user_set:
                    user_set.remove(reaction)
                    reactions[reaction] = max(0, reactions.get(reaction, 0) - 1)
                else:
                    user_set.add(reaction)
                    reactions[reaction] = reactions.get(reaction, 0) + 1
            else:
                reactions[reaction] = reactions.get(reaction, 0) + 1
            return self._to_story_snapshot(entry, ref_now, user_id=uid)

    def record_unique_view(self, post_id: str, viewer_id: str, author_id: str) -> tuple[int, bool]:
        """Records a unique view on ``post_id``, ignoring self-views and duplicates.

        Returns:
            Tuple ``(unique_view_count, counted_as_new)``.
        """
        with self._lock:
            viewer = viewer_id.strip()
            viewers = self._post_viewers.setdefault(post_id, set())
            if not viewer or viewer == author_id or viewer in viewers or len(viewers) >= MAX_TRACKED_VIEWS_PER_POST:
                return len(viewers), False
            viewers.add(viewer)
            return len(viewers), True

    def post_unique_views(self, post_id: str) -> int:
        """Returns the number of unique non-author views recorded for ``post_id``."""
        with self._lock:
            return len(self._post_viewers.get(post_id, ()))

    def compute_profile_wallet(
        self,
        user_id: str,
        author_posts: list[tuple[str, int]],
        durable_vote_counts: dict[str, int] | None = None,
    ) -> ProfileWallet:
        """Computes anti-gaming Zing Coins wallet breakdown for ``user_id``.

        Args:
            user_id: Target fan identifier.
            author_posts: List of ``(post_id, likes)`` tuples authored by ``user_id``.
        """
        with self._lock:
            posts_count = len(author_posts)
            unique_views_total = 0
            view_coins = 0
            like_coins = 0
            for post_id, likes in author_posts:
                uviews = len(self._post_viewers.get(post_id, ()))
                unique_views_total += uviews
                view_coins += compute_view_coins(uviews)
                like_coins += min(COINS_PER_LIKE_POST_CAP, max(0, likes) * COINS_PER_LIKE_RECEIVED)

            vote_map = durable_vote_counts if durable_vote_counts is not None else self._user_vote_counts
            votes_count = vote_map.get(user_id, 0)
            comments_count = self._user_comment_counts.get(user_id, 0)
            post_coins = posts_count * COINS_PER_POST
            poll_coins = votes_count * COINS_PER_POLL_VOTE
            comment_coins = comments_count * COINS_PER_COMMENT
            total_coins = view_coins + like_coins + post_coins + poll_coins + comment_coins
            next_name, next_target, remaining = _next_reward(total_coins)
            return ProfileWallet(
                user_id=user_id,
                preferred_sport=DEFAULT_USER_SPORTS.get(user_id),
                arena_coins=total_coins,
                badge=_badge_for_xp(total_coins),
                unique_views_received=unique_views_total,
                view_coins=view_coins,
                like_coins=like_coins,
                post_coins=post_coins,
                poll_coins=poll_coins,
                comment_coins=comment_coins,
                posts_count=posts_count,
                votes_count=votes_count,
                comments_count=comments_count,
                next_reward_name=next_name,
                next_reward_target=next_target,
                next_reward_remaining=remaining,
            )

    def build_leaderboard(
        self,
        post_stats_by_author: dict[str, tuple[int, int]],
        sport: SportType | None = None,
        limit: int = 10,
        durable_vote_counts: dict[str, int] | None = None,
    ) -> list[LeaderboardEntry]:
        """Builds a deterministic fan leaderboard ranked by live Zing Coins.

        Args:
            post_stats_by_author: Mapping ``author_id -> (post_count, total_likes)``
                computed from posts matching ``sport`` (or all posts).
            sport: Optional sport filter.
            limit: Maximum number of rows returned.
        """
        with self._lock:
            vote_map = durable_vote_counts if durable_vote_counts is not None else self._user_vote_counts
            users: set[str] = set(post_stats_by_author.keys())
            users.update(vote_map.keys())
            users.update(self._user_comment_counts.keys())
            users.update(DEFAULT_USER_SPORTS.keys())

            rows: list[tuple[int, int, str, LeaderboardEntry]] = []
            for uid in users:
                pref = DEFAULT_USER_SPORTS.get(uid)
                if sport is not None and pref is not None and pref != sport:
                    continue
                posts_count, likes_total = post_stats_by_author.get(uid, (0, 0))
                votes_count = vote_map.get(uid, 0)
                comments_count = self._user_comment_counts.get(uid, 0)
                if sport is not None and posts_count == 0 and pref != sport:
                    continue
                xp = (
                    posts_count * COINS_PER_POST
                    + likes_total * COINS_PER_LIKE_RECEIVED
                    + votes_count * COINS_PER_POLL_VOTE
                    + comments_count * COINS_PER_COMMENT
                )
                streak = self._user_streaks.get(uid, 1 if xp > 0 else 0)
                rows.append(
                    (
                        -xp,
                        -streak,
                        uid,
                        LeaderboardEntry(
                            rank=0,
                            user_id=uid,
                            preferred_sport=pref,
                            xp=xp,
                            streak_days=streak,
                            posts_count=posts_count,
                            votes_count=votes_count,
                            comments_count=comments_count,
                            badge=_badge_for_xp(xp),
                        ),
                    )
                )

            rows.sort(key=lambda item: (item[0], item[1], item[2]))
            ranked: list[LeaderboardEntry] = []
            for idx, (_, _, _, entry) in enumerate(rows[: max(1, limit)], start=1):
                ranked.append(
                    LeaderboardEntry(
                        rank=idx,
                        user_id=entry.user_id,
                        preferred_sport=entry.preferred_sport,
                        xp=entry.xp,
                        streak_days=entry.streak_days,
                        posts_count=entry.posts_count,
                        votes_count=entry.votes_count,
                        comments_count=entry.comments_count,
                        badge=entry.badge,
                    )
                )
            return ranked


def build_default_engagement_store() -> EngagementStore:
    """Returns a seeded match-day poll & comment store for Cricket + Football."""
    polls = (
        PollRecord(
            poll_id="poll_cricket_powerplay",
            club_id="cricket_mumbai_strikers",
            sport="cricket",
            question="Who owns the first 6 overs tonight?",
            options=("Batting Blitz (55+ runs)", "New-Ball Swing (2+ wickets)", "Balanced (40-54 runs)"),
            closes_label="Closes at Toss",
        ),
        PollRecord(
            poll_id="poll_cricket_finisher",
            club_id="cricket_bengaluru_blazers",
            sport="cricket",
            question="Can the middle order chase 185+ under lights?",
            options=("Yes — comfortably", "Last-over thriller", "Bowlers defend it"),
            closes_label="Live Match Poll",
        ),
        PollRecord(
            poll_id="poll_football_derby",
            club_id="football_london_reds",
            sport="football",
            question="Derby prediction: who scores the opening goal?",
            options=("Home high press (<20')", "Counterattack goal", "Set-piece header"),
            closes_label="Closes at Kickoff",
        ),
        PollRecord(
            poll_id="poll_football_motm",
            club_id="football_madrid_whites",
            sport="football",
            question="Biggest difference-maker in the final third?",
            options=("Winger 1v1 pace", "Midfield through-balls", "Keeper big saves"),
            closes_label="Post-Match Debate",
        ),
    )
    store = EngagementStore(polls=polls)
    # Pre-seed realistic community poll counts + starter debate comments
    for poll_id, seed_counts in (
        ("poll_cricket_powerplay", (38, 29, 14)),
        ("poll_cricket_finisher", (22, 41, 19)),
        ("poll_football_derby", (34, 27, 16)),
        ("poll_football_motm", (29, 31, 11)),
    ):
        store._poll_counts[poll_id] = list(seed_counts)

    store.add_comment("post_000001", "fan_cricket", "That 144.8 kph yorker under lights gave me chills!")
    store.add_comment("post_000002", "fan_c001", "Best chase composure all season — pure timing.")
    store.add_comment("post_000004", "fan_football", "90+3' winner from the corner flag — stadium shook!")
    # Seed realistic unique views on starter posts (self-views ignored automatically).
    for pid, author, viewers in (
        ("post_000001", "fan_c001", [f"v{i}" for i in range(1, 26)]),
        ("post_000002", "fan_c002", [f"v{i}" for i in range(1, 37)]),
        ("post_000004", "fan_f001", [f"v{i}" for i in range(1, 50)]),
    ):
        for vid in viewers:
            store.record_unique_view(pid, vid, author)

    now_utc = datetime.now(timezone.utc)
    store.add_story(
        author_id="fan_c001",
        club_id="cricket_mumbai_strikers",
        sport="cricket",
        caption="Warm-up nets under floodlights — toss in 30 mins!",
        created_at=now_utc - timedelta(hours=2),
    )
    store.add_story(
        author_id="fan_c002",
        club_id="cricket_bengaluru_blazers",
        sport="cricket",
        caption="Fan stand chant practice before the chase begins!",
        created_at=now_utc - timedelta(hours=5),
    )
    store.add_story(
        author_id="fan_f001",
        club_id="football_london_reds",
        sport="football",
        caption="March to the ground — flags out everywhere!",
        created_at=now_utc - timedelta(hours=1),
    )
    store.react_story("story_000001", "fire")
    store.react_story("story_000001", "zing")
    store.react_story("story_000003", "clap")
    return store
