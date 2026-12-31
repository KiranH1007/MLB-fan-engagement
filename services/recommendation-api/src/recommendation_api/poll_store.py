"""SQLite-backed match fixture and poll store with automatic 24h TTL cleanup.

Persists matches, polls, raw per-voter rows, and permanent Zing Coins vote
credits across restarts. Raw ``poll_votes`` rows are purged 24 hours after a
match ends while compact poll summaries and earned Zing Coins remain intact.
"""

from __future__ import annotations

import json
import secrets
import sqlite3
import string
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

SportType = Literal["cricket", "football"]
MatchStatus = Literal["upcoming", "live", "ended"]
PollKind = Literal["pre_match", "break", "post_match"]
SquadHostType = Literal["friends", "creator"]

_INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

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


@dataclass(frozen=True)
class SquadRoomSnapshot:
    """Private or creator-hosted ZingSquad room with invite code."""

    room_id: str
    name: str
    sport: SportType
    owner_id: str
    host_type: SquadHostType
    invite_code: str
    youtube_url: str | None
    member_count: int
    joined: bool
    created_at: str


@dataclass(frozen=True)
class SquadReceiptSnapshot:
    """Shareable end-of-match bragging-rights receipt card for a squad room."""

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
                CREATE TABLE IF NOT EXISTS squad_rooms (
                    room_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    sport TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    host_type TEXT NOT NULL,
                    invite_code TEXT NOT NULL UNIQUE,
                    youtube_url TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS squad_members (
                    room_id TEXT NOT NULL REFERENCES squad_rooms(room_id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL,
                    joined_at TEXT NOT NULL,
                    PRIMARY KEY (room_id, user_id)
                );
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
                "Pre-Match Call · Locks at Toss",
            ),
            (
                "poll_cricket_finisher",
                "match_c_02",
                "cricket_bengaluru_blazers",
                "cricket",
                "break",
                "Innings break call: can Bengaluru chase 185+ under lights?",
                json.dumps(["Yes — comfortably", "Last-over thriller", "Mumbai defends it"]),
                json.dumps([22, 41, 19]),
                matches[1][6],  # closes at end of break/match window
                "Innings Break Call · 15–20 min window",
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
                "Pre-Match Call · Locks at Kickoff",
            ),
            (
                "poll_football_motm",
                "match_f_02",
                "football_madrid_whites",
                "football",
                "post_match",
                "Post-match verdict: biggest difference-maker in Madrid's win?",
                json.dumps(["Winger 1v1 pace", "Midfield through-balls", "Keeper big saves"]),
                json.dumps([29, 31, 11]),
                matches[3][6],  # already ended >24h ago
                "Post-Match Verdict · Closed",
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
            seed_ts = _to_iso(now - timedelta(hours=2))
            self._conn.executemany(
                "INSERT INTO squad_rooms VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    ("squad_c_01", "Hostel Cricket Crew", "cricket", "fan_cricket", "friends", "CRK101", None, seed_ts),
                    (
                        "squad_c_02",
                        "Boundary Breakdown Live",
                        "cricket",
                        "creator_kiran",
                        "creator",
                        "BBL202",
                        "https://www.youtube.com/",
                        seed_ts,
                    ),
                    ("squad_f_01", "Sunday Derby Squad", "football", "fan_football", "friends", "FTB303", None, seed_ts),
                ],
            )
            self._conn.executemany(
                "INSERT INTO squad_members VALUES (?, ?, ?)",
                [
                    ("squad_c_01", "fan_cricket", seed_ts),
                    ("squad_c_01", "fan_c001", seed_ts),
                    ("squad_c_01", "fan_c002", seed_ts),
                    ("squad_c_02", "creator_kiran", seed_ts),
                    ("squad_c_02", "fan_cricket", seed_ts),
                    ("squad_f_01", "fan_football", seed_ts),
                    ("squad_f_01", "fan_f001", seed_ts),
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

    def _generate_invite_code(self) -> str:
        for _ in range(20):
            code = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(6))
            exists = self._conn.execute(
                "SELECT 1 FROM squad_rooms WHERE invite_code = ?", (code,)
            ).fetchone()
            if exists is None:
                return code
        raise RuntimeError("Could not allocate unique squad invite code.")

    def create_squad(
        self,
        *,
        name: str,
        sport: SportType,
        owner_id: str,
        host_type: SquadHostType = "friends",
        youtube_url: str | None = None,
    ) -> SquadRoomSnapshot:
        """Creates a private or creator-hosted Squad Room with a 6-char invite code."""
        now_iso = _to_iso(_utc_now())
        with self._lock:
            code = self._generate_invite_code()
            room_id = f"squad_{code.lower()}"
            with self._conn:
                self._conn.execute(
                    "INSERT INTO squad_rooms VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (room_id, name, sport, owner_id, host_type, code, youtube_url, now_iso),
                )
                self._conn.execute(
                    "INSERT OR IGNORE INTO squad_members VALUES (?, ?, ?)",
                    (room_id, owner_id, now_iso),
                )
            return SquadRoomSnapshot(
                room_id=room_id,
                name=name,
                sport=sport,
                owner_id=owner_id,
                host_type=host_type,
                invite_code=code,
                youtube_url=youtube_url,
                member_count=1,
                joined=True,
                created_at=now_iso,
            )

    def list_squads(
        self,
        sport: SportType | None = None,
        user_id: str | None = None,
    ) -> list[SquadRoomSnapshot]:
        """Lists Squad Rooms with member counts and caller membership flag."""
        uid = user_id.strip() if user_id else None
        with self._lock:
            sql = """
                SELECT r.*,
                       (SELECT COUNT(*) FROM squad_members sm WHERE sm.room_id = r.room_id) AS member_count
                FROM squad_rooms r
            """
            params: list[str] = []
            if sport is not None:
                sql += " WHERE r.sport = ?"
                params.append(sport)
            sql += " ORDER BY member_count DESC, r.created_at DESC"
            rows = self._conn.execute(sql, params).fetchall()
            joined_set: set[str] = set()
            if uid:
                jrows = self._conn.execute(
                    "SELECT room_id FROM squad_members WHERE user_id = ?", (uid,)
                ).fetchall()
                joined_set = {jr["room_id"] for jr in jrows}
            return [
                SquadRoomSnapshot(
                    room_id=r["room_id"],
                    name=r["name"],
                    sport=r["sport"],
                    owner_id=r["owner_id"],
                    host_type=r["host_type"],
                    invite_code=r["invite_code"],
                    youtube_url=r["youtube_url"],
                    member_count=int(r["member_count"]),
                    joined=r["room_id"] in joined_set,
                    created_at=r["created_at"],
                )
                for r in rows
            ]

    def join_squad(self, invite_code: str, user_id: str) -> SquadRoomSnapshot:
        """Joins an existing Squad Room using its invite code (idempotent).

        Raises:
            KeyError: If no room matches ``invite_code``.
        """
        code = invite_code.strip().upper()
        uid = user_id.strip()
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM squad_rooms WHERE invite_code = ?", (code,)
            ).fetchone()
            if row is None:
                raise KeyError(code)
            with self._conn:
                self._conn.execute(
                    "INSERT OR IGNORE INTO squad_members VALUES (?, ?, ?)",
                    (row["room_id"], uid, _to_iso(_utc_now())),
                )
            count = self._conn.execute(
                "SELECT COUNT(*) FROM squad_members WHERE room_id = ?", (row["room_id"],)
            ).fetchone()[0]
            return SquadRoomSnapshot(
                room_id=row["room_id"],
                name=row["name"],
                sport=row["sport"],
                owner_id=row["owner_id"],
                host_type=row["host_type"],
                invite_code=row["invite_code"],
                youtube_url=row["youtube_url"],
                member_count=int(count),
                joined=True,
                created_at=row["created_at"],
            )

    def get_squad_receipt(self, room_id: str) -> SquadReceiptSnapshot:
        """Generates a deterministic shareable bragging-rights receipt for a room.

        Raises:
            KeyError: If ``room_id`` does not exist.
        """
        with self._lock:
            room = self._conn.execute(
                "SELECT * FROM squad_rooms WHERE room_id = ?", (room_id,)
            ).fetchone()
            if room is None:
                raise KeyError(room_id)
            members = self._conn.execute(
                "SELECT user_id FROM squad_members WHERE room_id = ?", (room_id,)
            ).fetchall()
            member_ids = [m["user_id"] for m in members]
            total_members = len(member_ids)
            top_caller = room["owner_id"]
            top_votes = -1
            for mid in member_ids:
                vrow = self._conn.execute(
                    "SELECT votes_count FROM user_vote_ledger WHERE user_id = ?", (mid,)
                ).fetchone()
                vc = int(vrow["votes_count"]) if vrow else 0
                if vc > top_votes or (vc == top_votes and mid < top_caller):
                    top_votes = vc
                    top_caller = mid

            match_row = self._conn.execute(
                "SELECT team_a, team_b FROM matches WHERE sport = ? ORDER BY ends_at DESC LIMIT 1",
                (room["sport"],),
            ).fetchone()
            match_label = (
                f"{match_row['team_a']} vs {match_row['team_b']}" if match_row else room["sport"].title()
            )
            accuracy = min(92, 60 + max(0, top_votes) * 8)
            headline = f"@{top_caller} leads {room['name']} on season calls"
            share_text = (
                f"ZingSquad Receipt · {room['name']} ({match_label}) — "
                f"@{top_caller} on top ({accuracy}% call accuracy). "
                f"Join with code {room['invite_code']} (free-to-play, zero betting)."
            )
            return SquadReceiptSnapshot(
                room_id=room["room_id"],
                room_name=room["name"],
                invite_code=room["invite_code"],
                sport=room["sport"],
                match_label=match_label,
                total_members=total_members,
                top_caller=top_caller,
                accuracy_pct=accuracy,
                headline=headline,
                share_text=share_text,
            )
