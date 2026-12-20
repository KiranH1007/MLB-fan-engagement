"""Generates trademark-free synthetic fan interaction JSONL data for local dev.

Produces deterministic sample records compatible with
``recommendation_api.data_pipeline`` so contributors can run, benchmark, and
demo the entire stack without any restricted third-party or hackathon datasets.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

_PLAYERS = (
    "player_01",
    "player_02",
    "player_03",
    "player_04",
    "player_05",
    "player_06",
)
_CONTENT_TYPES = ("video", "article", "highlight", "poll")


def generate_events(num_users: int = 50, events_per_user: int = 12, seed: int = 42) -> list[dict[str, str]]:
    """Creates deterministic synthetic fan-content interaction records.

    Args:
        num_users: Number of distinct synthetic fan IDs.
        events_per_user: Approximate interaction events generated per fan.
        seed: Random seed ensuring reproducible output.

    Returns:
        List of JSON-serializable interaction dictionaries.
    """
    rng = random.Random(seed)
    records: list[dict[str, str]] = []
    for uid in range(1, num_users + 1):
        user_id = f"fan_{uid:04d}"
        followed = rng.sample(_PLAYERS, k=rng.randint(1, 3))
        followed_csv = ",".join(followed)
        for idx in range(events_per_user):
            player = rng.choice(followed + [rng.choice(_PLAYERS)])
            ctype = rng.choice(_CONTENT_TYPES)
            slug = f"{player}-{ctype}-{idx % 5}"
            records.append(
                {
                    "user_id": user_id,
                    "followed_player_ids": followed_csv,
                    "player_tags": player,
                    "content_type": ctype,
                    "slug": slug,
                }
            )
    return records


def main() -> int:
    """CLI entrypoint writing synthetic JSONL events to disk."""
    parser = argparse.ArgumentParser(description="Generate synthetic fan interaction JSONL data.")
    parser.add_argument("--output", type=Path, default=Path("artifacts/synthetic_events.jsonl"))
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--events-per-user", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    events = generate_events(num_users=args.users, events_per_user=args.events_per_user, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for row in events:
            handle.write(json.dumps(row) + "\n")
    print(f"Wrote {len(events)} synthetic events to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
