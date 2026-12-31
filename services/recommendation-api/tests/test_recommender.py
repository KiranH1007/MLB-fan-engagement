"""Unit and ASGI contract tests for the recommendation service."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from recommendation_api.config import Settings  # noqa: E402
from recommendation_api.data_pipeline import (  # noqa: E402
    build_index_from_records,
    main as pipeline_main,
    write_index_json,
)
from recommendation_api.main import create_app  # noqa: E402
from recommendation_api.recommender import (  # noqa: E402
    RecommenderService,
    build_sample_index,
    load_index_from_json,
)


async def _asgi_request(app, method: str, path: str, query: str = "", body: bytes = b"") -> tuple[int, dict]:
    """Dispatches an in-memory ASGI request without requiring httpx."""
    messages: list[dict] = []
    sent_body = False

    async def receive() -> dict:
        nonlocal sent_body
        if not sent_body:
            sent_body = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        messages.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": query.encode("utf-8"),
        "headers": [(b"content-type", b"application/json"), (b"accept", b"application/json")],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }

    await app(scope, receive, send)
    start = next(m for m in messages if m["type"] == "http.response.start")
    headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in start.get("headers", [])}
    payload = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return start["status"], json.loads(payload.decode("utf-8")), headers


class TestRecommender(unittest.TestCase):
    """Tests core ranking, caching, and JSON artifact loading."""

    def test_personalized_ranking_is_deterministic_and_bounded(self) -> None:
        service = RecommenderService(build_sample_index())
        first, source1 = service.recommend("demo_user", limit=3)
        second, source2 = service.recommend("demo_user", limit=3)

        self.assertEqual(source1, "personalized")
        self.assertEqual(source2, "personalized")
        self.assertEqual(first, second)
        self.assertEqual(len(first), 3)
        self.assertEqual(first[0], "video:last-over-yorker-spell")

    def test_unknown_user_falls_back_to_popular(self) -> None:
        service = RecommenderService(build_sample_index())
        items, source = service.recommend("nonexistent_user", limit=2)
        self.assertEqual(source, "popular_fallback")
        self.assertEqual(len(items), 2)

    def test_data_pipeline_round_trips_json(self) -> None:
        records = [
            {
                "user_id": "u1",
                "followed_player_ids": "p1, p2",
                "player_tags": "p1",
                "content_type": "video",
                "slug": "Home-Run-1",
            },
            {
                "user_id": "u2",
                "followed_player_ids": "p2",
                "player_tags": "p2",
                "content_id": "article:top-prospect",
            },
            {
                "user_id": "u1",
                "followed_player_ids": "p1",
                "player_tags": "p1",
                "content_id": "video:home-run-1",
            },
        ]
        built = build_index_from_records(records, max_popular=5)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "index.json"
            write_index_json(built, target)
            loaded = load_index_from_json(target)

        service = RecommenderService(loaded)
        items, source = service.recommend("u1", limit=5)
        self.assertEqual(source, "personalized")
        self.assertEqual(items[0], "video:home-run-1")
        self.assertIn("article:top-prospect", items)

    def test_invalid_index_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"wrong": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_index_from_json(bad)

    def test_data_pipeline_cli_streams_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            in_file = Path(tmp) / "events.jsonl"
            out_file = Path(tmp) / "index.json"
            lines = [
                json.dumps({"user_id": "u9", "followed_player_ids": "p9", "player_tags": "p9", "content_id": "video:walkoff"}),
                json.dumps({"user_id": "u9", "followed_player_ids": "p9", "player_tags": "p9", "content_type": "article", "slug": "Box-Score"}),
            ]
            in_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
            exit_code = pipeline_main(["--input", str(in_file), "--output", str(out_file), "--max-popular", "5"])
            self.assertEqual(exit_code, 0)
            loaded = load_index_from_json(out_file)
            self.assertEqual(loaded.user_players["u9"], ("p9",))
            self.assertIn("article:box-score", loaded.player_content["p9"])


class TestApiEndpoints(unittest.TestCase):
    """Tests FastAPI HTTP routes via in-memory ASGI dispatch."""

    def test_health_ready_and_recommendations_flow(self) -> None:
        app = create_app(Settings(allow_sample_data=True))

        async def run_flow() -> None:
            async with app.router.lifespan_context(app):
                status, data, headers = await _asgi_request(app, "GET", "/healthz")
                self.assertEqual(status, 200)
                self.assertEqual(data["status"], "ok")
                self.assertIn("x-request-id", headers)
                self.assertIn("x-response-time-ms", headers)

                status, data, _ = await _asgi_request(app, "GET", "/readyz")
                self.assertEqual(status, 200)
                self.assertEqual(data["status"], "ready")
                self.assertGreater(data["user_count"], 0)

                status, data, _ = await _asgi_request(app, "GET", "/v1/recommendations", "user_id=demo_user&limit=2")
                self.assertEqual(status, 200)
                self.assertEqual(data["source"], "personalized")
                self.assertEqual(len(data["recommendations"]), 2)

                body = json.dumps({"user_id": "unknown", "limit": 2}).encode("utf-8")
                status, data, _ = await _asgi_request(app, "POST", "/v1/recommendations", body=body)
                self.assertEqual(status, 200)
                self.assertEqual(data["source"], "popular_fallback")

                status, _, _ = await _asgi_request(app, "GET", "/v1/recommendations")
                self.assertEqual(status, 400)

                status, data, _ = await _asgi_request(app, "GET", "/", "userid=demo_user&limit=1")
                self.assertEqual(status, 200)
                self.assertEqual(len(data["recommendations"]), 1)

        asyncio.run(run_flow())

    def test_missing_index_fails_fast_when_sample_disabled(self) -> None:
        app = create_app(Settings(allow_sample_data=False, index_path=Path("/does/not/exist.json")))

        async def run_fail() -> None:
            async with app.router.lifespan_context(app):
                pass

        with self.assertRaises(RuntimeError):
            asyncio.run(run_fail())


if __name__ == "__main__":
    unittest.main()
