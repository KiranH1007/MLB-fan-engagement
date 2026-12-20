"""Offline data pipeline helpers for building safe JSON recommendation indexes.

Extracts the core aggregation logic from ``notebooks/content_recommendation.ipynb``
without requiring Colab or unsafe ``pickle`` serialization.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Iterator, Mapping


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


def iter_json_records(input_path: Path) -> Iterator[Mapping[str, object]]:
    """Streams interaction records from a JSON/JSONL file or directory.

    Handles JSON arrays, single JSON objects, and newline-delimited JSON
    without loading entire directories into memory at once.

    Args:
        input_path: Path to a ``.json``/``.jsonl`` file or directory containing them.

    Yields:
        Individual interaction record dictionaries.

    Raises:
        FileNotFoundError: If ``input_path`` does not exist.
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Input path not found: {input_path}")

    files = sorted(
        p for p in ([input_path] if input_path.is_file() else input_path.rglob("*"))
        if p.is_file() and p.suffix.lower() in {".json", ".jsonl"}
    )
    for file_path in files:
        with file_path.open("r", encoding="utf-8") as handle:
            first_char = ""
            while True:
                ch = handle.read(1)
                if not ch or not ch.isspace():
                    first_char = ch
                    break
            handle.seek(0)
            if not first_char:
                continue
            if file_path.suffix.lower() == ".jsonl":
                for line in handle:
                    stripped = line.strip()
                    if stripped:
                        item = json.loads(stripped)
                        if isinstance(item, dict):
                            yield item
                continue
            try:
                payload = json.load(handle)
                if isinstance(payload, list):
                    for item in payload:
                        if isinstance(item, dict):
                            yield item
                elif isinstance(payload, dict):
                    yield payload
            except json.JSONDecodeError:
                handle.seek(0)
                for line in handle:
                    stripped = line.strip()
                    if stripped:
                        item = json.loads(stripped)
                        if isinstance(item, dict):
                            yield item


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint that builds a JSON recommendation index from raw files.

    Args:
        argv: Optional CLI argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code (``0`` on success).
    """
    parser = argparse.ArgumentParser(description="Build a safe JSON recommendation index from JSON/JSONL records.")
    parser.add_argument("--input", required=True, type=Path, help="Input JSON/JSONL file or directory.")
    parser.add_argument("--output", required=True, type=Path, help="Output JSON index artifact path.")
    parser.add_argument("--max-popular", type=int, default=100, help="Max globally popular fallback items.")
    args = parser.parse_args(argv)

    index_data = build_index_from_records(iter_json_records(args.input), max_popular=args.max_popular)
    write_index_json(index_data, args.output)
    print(
        f"Wrote index to {args.output} "
        f"(users={len(index_data['user_players'])}, players={len(index_data['player_content'])}, "
        f"popular={len(index_data['popular_content'])})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
