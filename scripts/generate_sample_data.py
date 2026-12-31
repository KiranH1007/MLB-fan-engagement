"""Generates trademark-free Cricket + Football synthetic data for ArenaClub.

Produces deterministic sample fan clubs, athletes, victory-stat posts, and
interaction JSONL records compatible with ``recommendation_api.data_pipeline``.
All club and athlete identifiers are fictional and generic to avoid third-party
trademark issues.
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_CLUBS: tuple[dict[str, Any], ...] = (
    {
        "club_id": "cricket_mumbai_strikers",
        "name": "Mumbai Strikers Club",
        "sport": "cricket",
        "city": "Mumbai",
        "athlete_ids": ["athlete_c01", "athlete_c02"],
    },
    {
        "club_id": "cricket_bengaluru_blazers",
        "name": "Bengaluru Blazers Club",
        "sport": "cricket",
        "city": "Bengaluru",
        "athlete_ids": ["athlete_c03", "athlete_c04"],
    },
    {
        "club_id": "cricket_chennai_waves",
        "name": "Chennai Waves Club",
        "sport": "cricket",
        "city": "Chennai",
        "athlete_ids": ["athlete_c05", "athlete_c06"],
    },
    {
        "club_id": "football_london_reds",
        "name": "London Reds Club",
        "sport": "football",
        "city": "London",
        "athlete_ids": ["athlete_f01", "athlete_f02"],
    },
    {
        "club_id": "football_madrid_whites",
        "name": "Madrid Whites Club",
        "sport": "football",
        "city": "Madrid",
        "athlete_ids": ["athlete_f03", "athlete_f04"],
    },
    {
        "club_id": "football_milan_blues",
        "name": "Milan Blues Club",
        "sport": "football",
        "city": "Milan",
        "athlete_ids": ["athlete_f05", "athlete_f06"],
    },
)

_ATHLETES_BY_CLUB: dict[str, tuple[str, ...]] = {
    club["club_id"]: tuple(club["athlete_ids"]) for club in _CLUBS
}
_ALL_ATHLETES: tuple[str, ...] = tuple(
    athlete for club in _CLUBS for athlete in club["athlete_ids"]
)
_ATHLETE_TO_CLUB: dict[str, dict[str, Any]] = {
    athlete: club for club in _CLUBS for athlete in club["athlete_ids"]
}
_CONTENT_TYPES = ("video", "article", "highlight", "victory_stat")

_CRICKET_HEADLINES = (
    "Unbeaten {runs}* powers a thrilling final-over chase",
    "Death-overs spell bags {wickets} wickets to defend a tight total",
    "Powerplay blitz racks up {runs} off {balls} balls under lights",
    "Disciplined middle-overs squeeze turns the match on its head",
)
_FOOTBALL_HEADLINES = (
    "Stoppage-time winner seals a dramatic {goals}-goal night",
    "Relentless high press forces {turnovers} turnovers in final third",
    "Clinical counterattack unlocks a clean away victory",
    "Defensive unit locks down a clean sheet against top rivals",
)


def generate_clubs() -> list[dict[str, Any]]:
    """Returns trademark-free Cricket + Football fan club definitions."""
    return [dict(club, athlete_ids=list(club["athlete_ids"])) for club in _CLUBS]


def generate_victory_posts(num_posts: int = 24, seed: int = 42) -> list[dict[str, Any]]:
    """Creates deterministic Cricket + Football victory-stat posts.

    Args:
        num_posts: Total number of posts to generate across all clubs.
        seed: Random seed ensuring reproducible output.

    Returns:
        List of JSON-serializable victory-stat post dictionaries.
    """
    rng = random.Random(seed)
    base_time = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    posts: list[dict[str, Any]] = []

    for idx in range(1, max(0, num_posts) + 1):
        club = _CLUBS[(idx - 1) % len(_CLUBS)]
        sport = str(club["sport"])
        athlete = rng.choice(_ATHLETES_BY_CLUB[club["club_id"]])
        created_at = (base_time + timedelta(minutes=idx * 7)).isoformat().replace("+00:00", "Z")

        if sport == "cricket":
            runs = rng.randint(42, 108)
            balls = rng.randint(24, 62)
            wickets = rng.randint(1, 4)
            stats: dict[str, int | float | str | bool] = {
                "runs": runs,
                "balls": balls,
                "strike_rate": round((runs / balls) * 100.0, 1),
                "wickets": wickets,
            }
            headline = rng.choice(_CRICKET_HEADLINES).format(runs=runs, balls=balls, wickets=wickets)
            tags = ["cricket", athlete, "match-moment"]
        else:
            goals = rng.randint(1, 3)
            turnovers = rng.randint(8, 16)
            stats = {
                "goals": goals,
                "xg": round(rng.uniform(0.6, 2.4), 2),
                "pass_acc_pct": round(rng.uniform(82.0, 95.0), 1),
                "clean_sheet": rng.choice((True, False)),
            }
            headline = rng.choice(_FOOTBALL_HEADLINES).format(goals=goals, turnovers=turnovers)
            tags = ["football", athlete, "match-moment"]

        posts.append(
            {
                "author_id": f"fan_{rng.randint(1, 50):04d}",
                "club_id": club["club_id"],
                "sport": sport,
                "headline": headline,
                "stats": stats,
                "tags": tags,
                "created_at": created_at,
            }
        )
    return posts


def generate_events(num_users: int = 50, events_per_user: int = 12, seed: int = 42) -> list[dict[str, str]]:
    """Creates deterministic synthetic ArenaClub fan-content interaction records.

    Output stays directly compatible with
    :func:`recommendation_api.data_pipeline.build_index_from_records`.

    Args:
        num_users: Number of distinct synthetic fan IDs.
        events_per_user: Interaction events generated per fan.
        seed: Random seed ensuring reproducible output.

    Returns:
        List of JSON-serializable interaction dictionaries.
    """
    rng = random.Random(seed)
    records: list[dict[str, str]] = []
    for uid in range(1, max(0, num_users) + 1):
        user_id = f"fan_{uid:04d}"
        followed = rng.sample(_ALL_ATHLETES, k=rng.randint(1, 3))
        followed_csv = ",".join(followed)
        for idx in range(max(0, events_per_user)):
            athlete = rng.choice(followed + [rng.choice(_ALL_ATHLETES)])
            club = _ATHLETE_TO_CLUB[athlete]
            ctype = rng.choice(_CONTENT_TYPES)
            slug = f"{club['sport']}-{athlete}-{ctype}-{idx % 5}"
            records.append(
                {
                    "user_id": user_id,
                    "sport": str(club["sport"]),
                    "club_id": str(club["club_id"]),
                    "followed_player_ids": followed_csv,
                    "player_tags": athlete,
                    "content_type": ctype,
                    "slug": slug,
                    "content_id": f"{ctype}:{slug}",
                }
            )
    return records


def _write_jsonl(rows: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def main() -> int:
    """CLI entrypoint writing synthetic ArenaClub JSONL datasets to disk."""
    parser = argparse.ArgumentParser(description="Generate trademark-free Cricket + Football ArenaClub JSONL data.")
    parser.add_argument("--output", type=Path, default=Path("artifacts/synthetic_events.jsonl"))
    parser.add_argument("--posts-output", type=Path, default=None, help="Optional path for victory-stat posts JSONL.")
    parser.add_argument("--clubs-output", type=Path, default=None, help="Optional path for fan clubs JSON.")
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--events-per-user", type=int, default=12)
    parser.add_argument("--posts", type=int, default=24)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    events = generate_events(num_users=args.users, events_per_user=args.events_per_user, seed=args.seed)
    _write_jsonl(events, args.output)
    print(f"Wrote {len(events)} ArenaClub synthetic events to {args.output}")

    if args.posts_output is not None:
        posts = generate_victory_posts(num_posts=args.posts, seed=args.seed)
        _write_jsonl(posts, args.posts_output)
        print(f"Wrote {len(posts)} ArenaClub victory-stat posts to {args.posts_output}")

    if args.clubs_output is not None:
        clubs = generate_clubs()
        args.clubs_output.parent.mkdir(parents=True, exist_ok=True)
        args.clubs_output.write_text(json.dumps(clubs, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {len(clubs)} ArenaClub fan clubs to {args.clubs_output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
