"""SQLite-backed match fixture and poll store with automatic 24h TTL cleanup.

Persists matches, polls, raw per-voter rows, and permanent Arena Coins vote
credits across restarts. Raw ``poll_votes`` rows are purged 24 hours after a
match ends while compact poll summaries and earned Arena Coins remain intact.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

SportType = Literal["cricket", "football"]
MatchStatus = Literal["upcoming", "live", "ended"]
PollKind = Literal["pre_match", "live"]

RAW_VOTE_RETENTION = timedelta(hours=24)
COINS_PER_POLL_VOTE = 10


def _parse_iso(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class MatchPollSnapshot:
    """Rich read model combining match fixture context and poll state."""

    poll_id: str
    match_id: str
    club_id: str
    sport: SportType
    team_a: str
    team_b: str
    venue: str
    match_starts_at: str
    match_ends_at: str
    match_status: MatchStatus
    poll_kind: PollKind
    question: str
    options: tuple[str, ...]
    counts: tuple[int, ...]
    total_votes: int
    closes_at: str
    closes_label: str
    is_open: bool
    raw_votes_purged: bool
    user_vote: int | None


class SqlitePollStore:
    """Thread-safe SQLite store for match fixtures, polls, votes, and TTL purge."""

    def __init__(self, db_path: Path | str = ":memory:") -> None:
        self._lock = threading.RLock()
        self._is_memory = str(db_path) == ":memory:"
        if not self._is_memory:
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        if not self._is_memory:
            self._conn.execute("PRAGMA journal_mode = WAL")
        self._init_schema()
        self._seed_if_empty()

    def close(self) -> None:
        """Closes the underlying SQLite connection."""
        with self._lock:
            self._conn.close()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS matches (
                    match_id TEXT PRIMARY KEY,
                    sport TEXT NOT NULL,
                    team_a TEXT NOT NULL,
                    team_b TEXT NOT NULL,
                    venue TEXT NOT NULL,
                    starts_at TEXT NOT NULL,
                    ends_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS polls (
                    poll_id TEXT PRIMARY KEY,
                    match_id TEXT NOT NULL REFERENCES matches(match_id) ON DELETE CASCADE,
                    club_id TEXT NOT NULL,
                    sport TEXT NOT NULL,
                    poll_kind TEXT NOT NULL,
                    question TEXT NOT NULL,
                    options_json TEXT NOT NULL,
                    counts_json TEXT NOT NULL,
                    closes_at TEXT NOT NULL,
                    closes_label TEXT NOT NULL,
                    purged_at TEXT
                );
                CREATE TABLE IF NOT EXISTS poll_votes (
                    poll_id TEXT NOT NULL REFERENCES polls(poll_id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL,
                    option_index INTEGER NOT NULL,
                    voted_at TEXT NOT NULL,
                    PRIMARY KEY (poll_id, user_id)
                );
                CREATE TABLE IF NOT EXISTS user_vote_ledger (
                    user_id TEXT PRIMARY KEY,
                    votes_count INTEGER NOT NULL DEFAULT 0,
                    coins_earned INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_polls_sport ON polls(sport);
                CREATE INDEX IF NOT EXISTS idx_poll_votes_poll ON poll_votes(poll_id);
                """
            )

    def _seed_if_empty(self) -> None:
        count = self._conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
        if count > 0:
            return
        now = _utc_now()
        matches = (
            (
                "match_c_01",
                "cricket",
                "Mumbai Strikers",
                "Chennai Waves",
                "Wankhede Ground, Mumbai",
                _to_iso(now + timedelta(hours=3)),
                _to_iso(now + timedelta(hours=7)),
            ),
            (
                "match_c_02",
                "cricket",
                "Bengaluru Blazers",
                "Mumbai Strikers",
                "Chinnaswamy Arena, Bengaluru",
                _to_iso(now - timedelta(hours=1)),
                _to_iso(now + timedelta(hours=2)),
            ),
            (
                "match_f_01",
                "football",
                "London Reds",
                "Milan Blues",
                "North London Stadium",
                _to_iso(now + timedelta(hours=5)),
                _to_iso(now + timedelta(hours=7)),
            ),
            (
                "match_f_02",
                "football",
                "Madrid Whites",
                "London Reds",
                "Bernabéu District, Madrid",
                _to_iso(now - timedelta(hours=30)),
                _to_iso(now - timedelta(hours=28)),
            ),
        )
        polls = (
            (
                "poll_cricket_powerplay",
                "match_c_01",
                "cricket_mumbai_strikers",
                "cricket",
                "pre_match",
                "Who owns the first 6 overs?",
                json.dumps(["Mumbai Blitz (55+)", "Chennai Swing (2+ wkts)", "Balanced (40-54)"]),
                json.dumps([38, 29, 14]),
                matches[0][5],  # closes at toss/start
                "Closes at Toss",
            ),
            (
                "poll_cricket_finisher",
                "match_c_02",
                "cricket_bengaluru_blazers",
                "cricket",
                "live",
                "Can Bengaluru chase 185+ under lights?",
                json.dumps(["Yes — comfortably", "Last-over thriller", "Mumbai defends it"]),
                json.dumps([22, 41, 19]),
                matches[1][6],  # closes at full-time
                "Live · Closes at Full-Time",
            ),
            (
                "poll_football_derby",
                "match_f_01",
                "football_london_reds",
                "football",
                "pre_match",
                "Who scores the opening goal?",
                json.dumps(["London Reds (<20')", "Milan Blues counter", "Set-piece header"]),
                json.dumps([34, 27, 16]),
                matches[2][5],  # closes at kickoff
                "Closes at Kickoff",
            ),
            (
                "poll_football_motm",
                "match_f_02",
                "football_madrid_whites",
                "football",
                "live",
                "Biggest difference-maker in Madrid's win?",
                json.dumps(["Winger 1v1 pace", "Midfield through-balls", "Keeper big saves"]),
                json.dumps([29, 31, 11]),
                matches[3][6],  # already ended >24h ago
                "Ended · Voting Closed",
            ),
        )
        with self._conn:
            self._conn.executemany(
                "INSERT INTO matches VALUES (?, ?, ?, ?, ?, ?, ?)", matches
            )
            self._conn.executemany(
                "INSERT INTO polls VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", polls
            )
            # Seed a couple of raw vote rows on the ended match so TTL cleanup is verifiable.
            old_ts = _to_iso(now - timedelta(hours=29))
            self._conn.executemany(
                "INSERT INTO poll_votes VALUES (?, ?, ?, ?)",
                [
                    ("poll_football_motm", "fan_football", 1, old_ts),
                    ("poll_football_motm", "fan_f001", 0, old_ts),
                ],
            )
            self._conn.executemany(
                "INSERT INTO user_vote_ledger VALUES (?, ?, ?, ?)",
                [
                    ("fan_football", 1, COINS_PER_POLL_VOTE, old_ts),
                    ("fan_f001", 1, COINS_PER_POLL_VOTE, old_ts),
                ],
            )

    @staticmethod
    def _match_status(starts_at: str, ends_at: str, now: datetime) -> MatchStatus:
        start_dt = _parse_iso(starts_at)
        end_dt = _parse_iso(ends_at)
        if now < start_dt:
            return "upcoming"
        if now <= end_dt:
            return "live"
        return "ended"

    def _row_to_snapshot(self, row: sqlite3.Row, user_vote: int | None, now: datetime) -> MatchPollSnapshot:
        status = self._match_status(row["starts_at"], row["ends_at"], now)
        closes_dt = _parse_iso(row["closes_at"])
        is_open = now < closes_dt and status != "ended" and row["purged_at"] is None
        options = tuple(json.loads(row["options_json"]))
        counts = tuple(json.loads(row["counts_json"]))
        return MatchPollSnapshot(
            poll_id=row["poll_id"],
            match_id=row["match_id"],
            club_id=row["club_id"],
            sport=row["sport"],
            team_a=row["team_a"],
            team_b=row["team_b"],
            venue=row["venue"],
            match_starts_at=row["starts_at"],
            match_ends_at=row["ends_at"],
            match_status=status,
            poll_kind=row["poll_kind"],
            question=row["question"],
            options=options,
            counts=counts,
            total_votes=sum(counts),
            closes_at=row["closes_at"],
            closes_label=row["closes_label"] if is_open else "Ended · Voting Closed",
            is_open=is_open,
            raw_votes_purged=row["purged_at"] is not None,
            user_vote=user_vote,
        )

    def list_polls(
        self,
        sport: SportType | None = None,
        user_id: str | None = None,
        now: datetime | None = None,
    ) -> list[MatchPollSnapshot]:
        """Returns polls enriched with fixture metadata and open/closed status."""
        ref_now = now or _utc_now()
        with self._lock:
            sql = """
                SELECT p.*, m.team_a, m.team_b, m.venue, m.starts_at, m.ends_at
                FROM polls p
                JOIN matches m ON m.match_id = p.match_id
            """
            params: list[str] = []
            if sport is not None:
                sql += " WHERE p.sport = ?"
                params.append(sport)
            sql += " ORDER BY m.ends_at DESC, p.poll_id ASC"
            rows = self._conn.execute(sql, params).fetchall()

            user_votes: dict[str, int] = {}
            if user_id and user_id.strip():
                vrows = self._conn.execute(
                    "SELECT poll_id, option_index FROM poll_votes WHERE user_id = ?",
                    (user_id.strip(),),
                ).fetchall()
                user_votes = {vr["poll_id"]: int(vr["option_index"]) for vr in vrows}

            return [self._row_to_snapshot(r, user_votes.get(r["poll_id"]), ref_now) for r in rows]

    def vote_poll(
        self,
        poll_id: str,
        user_id: str,
        option_index: int,
        now: datetime | None = None,
    ) -> tuple[MatchPollSnapshot, bool]:
        """Records one idempotent vote atomically, rejecting closed polls.

        Raises:
            KeyError: If ``poll_id`` does not exist.
            IndexError: If ``option_index`` is invalid.
            PermissionError: If voting window has closed for the match.
        """
        ref_now = now or _utc_now()
        uid = user_id.strip()
        with self._lock:
            row = self._conn.execute(
                """
                SELECT p.*, m.team_a, m.team_b, m.venue, m.starts_at, m.ends_at
                FROM polls p JOIN matches m ON m.match_id = p.match_id
                WHERE p.poll_id = ?
                """,
                (poll_id,),
            ).fetchone()
            if row is None:
                raise KeyError(poll_id)

            options = json.loads(row["options_json"])
            if option_index < 0 or option_index >= len(options):
                raise IndexError(option_index)

            status = self._match_status(row["starts_at"], row["ends_at"], ref_now)
            closes_dt = _parse_iso(row["closes_at"])
            if ref_now >= closes_dt or status == "ended" or row["purged_at"] is not None:
                raise PermissionError(f"Poll '{poll_id}' is closed for voting.")

            existing = self._conn.execute(
                "SELECT option_index FROM poll_votes WHERE poll_id = ? AND user_id = ?",
                (poll_id, uid),
            ).fetchone()
            already_voted = existing is not None
            if not already_voted:
                counts = json.loads(row["counts_json"])
                counts[option_index] += 1
                ts = _to_iso(ref_now)
                with self._conn:
                    self._conn.execute(
                        "INSERT INTO poll_votes VALUES (?, ?, ?, ?)",
                        (poll_id, uid, option_index, ts),
                    )
                    self._conn.execute(
                        "UPDATE polls SET counts_json = ? WHERE poll_id = ?",
                        (json.dumps(counts), poll_id),
                    )
                    self._conn.execute(
                        """
                        INSERT INTO user_vote_ledger (user_id, votes_count, coins_earned, updated_at)
                        VALUES (?, 1, ?, ?)
                        ON CONFLICT(user_id) DO UPDATE SET
                            votes_count = votes_count + 1,
                            coins_earned = coins_earned + ?,
                            updated_at = ?
                        """,
                        (uid, COINS_PER_POLL_VOTE, ts, COINS_PER_POLL_VOTE, ts),
                    )
                row = self._conn.execute(
                    """
                    SELECT p.*, m.team_a, m.team_b, m.venue, m.starts_at, m.ends_at
                    FROM polls p JOIN matches m ON m.match_id = p.match_id
                    WHERE p.poll_id = ?
                    """,
                    (poll_id,),
                ).fetchone()
                selected = option_index
            else:
                selected = int(existing["option_index"])

            return self._row_to_snapshot(row, selected, ref_now), already_voted

    def user_vote_counts(self) -> dict[str, int]:
        """Returns durable per-user vote totals (preserved after raw vote TTL purge)."""
        with self._lock:
            rows = self._conn.execute("SELECT user_id, votes_count FROM user_vote_ledger").fetchall()
            return {r["user_id"]: int(r["votes_count"]) for r in rows}

    def purge_expired_votes(self, now: datetime | None = None) -> tuple[int, int]:
        """Deletes raw ``poll_votes`` rows 24h after match end while preserving summaries & coins.

        Returns:
            Tuple ``(polls_purged, vote_rows_deleted)``.
        """
        ref_now = now or _utc_now()
        cutoff = ref_now - RAW_VOTE_RETENTION
        polls_purged = 0
        vote_rows_deleted = 0
        with self._lock:
            candidates = self._conn.execute(
                """
                SELECT p.poll_id, m.ends_at
                FROM polls p JOIN matches m ON m.match_id = p.match_id
                WHERE p.purged_at IS NULL
                """
            ).fetchall()
            ts = _to_iso(ref_now)
            with self._conn:
                for cand in candidates:
                    if _parse_iso(cand["ends_at"]) <= cutoff:
                        cur = self._conn.execute(
                            "DELETE FROM poll_votes WHERE poll_id = ?", (cand["poll_id"],)
                        )
                        vote_rows_deleted += max(0, cur.rowcount)
                        self._conn.execute(
                            "UPDATE polls SET purged_at = ? WHERE poll_id = ?",
                            (ts, cand["poll_id"]),
                        )
                        polls_purged += 1
        return polls_purged, vote_rows_deleted
