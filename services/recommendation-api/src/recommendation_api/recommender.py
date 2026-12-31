"""Deterministic, in-memory content recommender with safe JSON artifacts.

Replaces the legacy Cloud Function implementation that called ``pickle.load`` on
every HTTP request (slow and vulnerable to arbitrary code execution).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Mapping

logger = logging.getLogger(__name__)

_CACHE_MAX_SIZE = 1024


@dataclass(frozen=True)
class RecommendationIndex:
    """Immutable lookup structures powering O(k) recommendation serving.

    Attributes:
        user_players: Mapping from ``user_id`` to tuple of followed ``player_id`` values.
        player_content: Mapping from ``player_id`` to ordered tuple of ``content_id`` values.
        popular_content: Ordered tuple of globally popular ``content_id`` fallback items.
    """

    user_players: Mapping[str, tuple[str, ...]]
    player_content: Mapping[str, tuple[str, ...]]
    popular_content: tuple[str, ...]

    @property
    def popularity_rank(self) -> dict[str, int]:
        """Builds a lookup table mapping content IDs to their global popularity rank."""
        return {cid: idx for idx, cid in enumerate(self.popular_content)}


def build_sample_index() -> RecommendationIndex:
    """Returns a small, deterministic, trademark-free index for local dev and tests."""
    return RecommendationIndex(
        user_players={
            "demo_user": ("player_01", "player_02"),
            "fan_west": ("player_01", "player_03"),
        },
        player_content={
            "player_01": (
                "video:ninth-inning-walkoff",
                "article:two-way-player-breakdown",
                "video:late-inning-rally",
            ),
            "player_02": (
                "video:upper-deck-homer",
                "article:season-mvp-race-update",
            ),
            "player_03": (
                "video:diving-outfield-catch",
                "article:leadoff-splits-analysis",
            ),
        },
        popular_content=(
            "video:ninth-inning-walkoff",
            "video:upper-deck-homer",
            "video:diving-outfield-catch",
            "article:season-mvp-race-update",
            "article:two-way-player-breakdown",
        ),
    )


def load_index_from_json(path: Path) -> RecommendationIndex:
    """Loads and validates a recommendation index from a JSON file.

    Expected JSON keys:
        - ``user_players``: ``dict[str, list[str]]``
        - ``player_content``: ``dict[str, list[str]]``
        - ``popular_content``: ``list[str]``

    Args:
        path: Path to the JSON artifact file.

    Returns:
        Validated immutable :class:`RecommendationIndex`.

    Raises:
        FileNotFoundError: If ``path`` does not exist.
        ValueError: If required keys are missing or have invalid types.
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Recommendation index JSON root must be an object.")

    user_players_raw = raw.get("user_players")
    player_content_raw = raw.get("player_content")
    popular_raw = raw.get("popular_content")

    if not isinstance(user_players_raw, dict) or not isinstance(player_content_raw, dict) or not isinstance(popular_raw, list):
        raise ValueError("Index JSON must contain dict 'user_players', dict 'player_content', and list 'popular_content'.")

    user_players = {str(k): tuple(str(p) for p in v) for k, v in user_players_raw.items()}
    player_content = {str(k): tuple(str(c) for c in v) for k, v in player_content_raw.items()}
    popular_content = tuple(str(c) for c in popular_raw)
    return RecommendationIndex(
        user_players=user_players,
        player_content=player_content,
        popular_content=popular_content,
    )


class RecommenderService:
    """Serves deterministic, bounded personalized recommendations with LRU caching."""

    def __init__(self, index: RecommendationIndex) -> None:
        """Initializes the service with a preloaded immutable index.

        Args:
            index: Loaded recommendation lookup tables.
        """
        self._index = index
        self._rank = index.popularity_rank
        self._cached_recommend = lru_cache(maxsize=_CACHE_MAX_SIZE)(self._compute_recommendations)

    @property
    def user_count(self) -> int:
        """Returns the number of indexed users."""
        return len(self._index.user_players)

    @property
    def popular_count(self) -> int:
        """Returns the number of fallback popular items."""
        return len(self._index.popular_content)

    def followed_players(self, user_id: str) -> tuple[str, ...]:
        """Returns indexed athlete/player IDs followed by ``user_id``.

        Args:
            user_id: Non-empty fan identifier.

        Returns:
            Tuple of followed player/athlete IDs (empty if user is unknown).
        """
        return self._index.user_players.get(user_id.strip(), ())

    def _compute_recommendations(self, user_id: str, limit: int) -> tuple[tuple[str, ...], str]:
        """Computes deterministically ranked content IDs for a user.

        Sorting uses global popularity rank first and lexical order as a tie-breaker
        so results stay stable across runs.
        """
        candidates: set[str] = set()
        for player_id in self._index.user_players.get(user_id, ()):
            candidates.update(self._index.player_content.get(player_id, ()))

        if candidates:
            fallback_rank = len(self._rank)
            ranked = sorted(candidates, key=lambda cid: (self._rank.get(cid, fallback_rank), cid))
            source = "personalized"
        else:
            ranked = list(self._index.popular_content)
            source = "popular_fallback"

        return tuple(ranked[:limit]), source

    def recommend(self, user_id: str, limit: int = 10) -> tuple[list[str], str]:
        """Returns ranked recommendations for ``user_id``.

        Args:
            user_id: Non-empty fan identifier.
            limit: Maximum number of items to return (clamped to ``>= 1``).

        Returns:
            A tuple ``(content_ids, source)``.
        """
        safe_limit = max(1, limit)
        items, source = self._cached_recommend(user_id.strip(), safe_limit)
        return list(items), source
