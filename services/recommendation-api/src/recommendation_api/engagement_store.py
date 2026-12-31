"""Bounded in-memory engagement store for ArenaClub comments, polls, and leaderboard XP."""

from __future__ import annotations

import threading
from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

SportType = Literal["cricket", "football"]

MAX_COMMENTS_PER_POST = 100
MAX_POLL_VOTES_PER_USER = 500
XP_PER_POST = 25
XP_PER_LIKE_RECEIVED = 2
XP_PER_POLL_VOTE = 10
XP_PER_COMMENT = 5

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


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _badge_for_xp(xp: int) -> str:
    if xp >= 150:
        return "Captain"
    if xp >= 75:
        return "Superfan"
    return "Rookie"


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

    def build_leaderboard(
        self,
        post_stats_by_author: dict[str, tuple[int, int]],
        sport: SportType | None = None,
        limit: int = 10,
    ) -> list[LeaderboardEntry]:
        """Builds a deterministic fan leaderboard ranked by live Club XP.

        Args:
            post_stats_by_author: Mapping ``author_id -> (post_count, total_likes)``
                computed from posts matching ``sport`` (or all posts).
            sport: Optional sport filter.
            limit: Maximum number of rows returned.
        """
        with self._lock:
            users: set[str] = set(post_stats_by_author.keys())
            users.update(self._user_vote_counts.keys())
            users.update(self._user_comment_counts.keys())
            users.update(DEFAULT_USER_SPORTS.keys())

            rows: list[tuple[int, int, str, LeaderboardEntry]] = []
            for uid in users:
                pref = DEFAULT_USER_SPORTS.get(uid)
                if sport is not None and pref is not None and pref != sport:
                    continue
                posts_count, likes_total = post_stats_by_author.get(uid, (0, 0))
                votes_count = self._user_vote_counts.get(uid, 0)
                comments_count = self._user_comment_counts.get(uid, 0)
                if sport is not None and posts_count == 0 and pref != sport:
                    continue
                xp = (
                    posts_count * XP_PER_POST
                    + likes_total * XP_PER_LIKE_RECEIVED
                    + votes_count * XP_PER_POLL_VOTE
                    + comments_count * XP_PER_COMMENT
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
    return store
