"""Offline data pipeline helpers for building safe JSON recommendation indexes.

Extracts the core aggregation logic from ``notebooks/content_recommendation.ipynb``
without requiring Colab or unsafe ``pickle`` serialization.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Mapping


def build_index_from_records(records: Iterable[Mapping[str, object]], max_popular: int = 100) -> dict[str, object]:
    """Aggregates raw interaction records into a JSON-serializable recommendation index.

    Processes records in a single O(n) streaming pass to keep memory usage bounded.

    Args:
        records: Iterable of dicts containing ``user_id``, ``followed_player_ids``,
            ``player_tags``, and ``content_id`` (or ``content_type`` + ``slug``).
        max_popular: Maximum number of globally popular content IDs to keep.

    Returns:
        Dictionary matching :func:`recommendation_api.recommender.load_index_from_json`.
    """
    user_players: dict[str, set[str]] = defaultdict(set)
    player_content: dict[str, set[str]] = defaultdict(set)
    popularity: Counter[str] = Counter()

    for row in records:
        user_id = str(row.get("user_id") or "").strip()
        content_id = str(row.get("content_id") or "").strip()
        if not content_id:
            ctype = str(row.get("content_type") or "").strip()
            slug = str(row.get("slug") or "").strip().lower()
            if ctype and slug:
                content_id = f"{ctype}:{slug}"

        if content_id:
            popularity[content_id] += 1

        followed_raw = str(row.get("followed_player_ids") or "")
        if user_id and followed_raw:
            for pid in followed_raw.split(","):
                cleaned = pid.strip()
                if cleaned:
                    user_players[user_id].add(cleaned)

        tags_raw = str(row.get("player_tags") or "")
        if content_id and tags_raw:
            for tag in tags_raw.split(","):
                cleaned = tag.strip()
                if cleaned:
                    player_content[cleaned].add(content_id)

    popular_list = [cid for cid, _ in popularity.most_common(max(1, max_popular))]
    return {
        "user_players": {k: sorted(v) for k, v in sorted(user_players.items())},
        "player_content": {k: sorted(v) for k, v in sorted(player_content.items())},
        "popular_content": popular_list,
    }


def write_index_json(index_data: Mapping[str, object], output_path: Path) -> None:
    """Writes a recommendation index dictionary to disk as compact UTF-8 JSON.

    Args:
        index_data: JSON-serializable index mapping produced by
            :func:`build_index_from_records`.
        output_path: Destination file path; parent directories are created if absent.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(index_data, separators=(",", ":")), encoding="utf-8")
