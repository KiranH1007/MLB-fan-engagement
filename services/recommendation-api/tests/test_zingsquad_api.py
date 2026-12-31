"""Unit and ASGI contract tests for ZingSquad clubs, posts, follows, and feed."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from recommendation_api.club_store import build_default_club_store  # noqa: E402
from recommendation_api.config import Settings  # noqa: E402
from recommendation_api.data_pipeline import build_index_from_records  # noqa: E402
from recommendation_api.main import create_app  # noqa: E402
from test_recommender import _asgi_request  # noqa: E402


class TestClubStoreBounds(unittest.TestCase):
    """Tests bounded memory eviction and idempotent follow bookkeeping."""

    def test_fifo_post_eviction_keeps_store_bounded(self) -> None:
        store = build_default_club_store(max_posts=3)
        self.assertEqual(store.post_count, 3)

        p4 = store.create_post(
            author_id="fan_01",
            club_id="cricket_mumbai_strikers",
            sport="cricket",
            headline="Fresh fourth victory post triggers FIFO eviction",
            stats={"runs": 54},
            tags=["cricket"],
        )
        self.assertEqual(store.post_count, 3)
        self.assertEqual(p4.post_id, "post_000009")

        # Oldest seeded posts (1..3) should have been evicted as new posts arrived.
        p5 = store.create_post(
            author_id="fan_01",
            club_id="cricket_mumbai_strikers",
            sport="cricket",
            headline="Fifth post keeps post count capped at three",
            stats={"wickets": 2},
        )
        p6 = store.create_post(
            author_id="fan_01",
            club_id="football_london_reds",
            sport="football",
            headline="Sixth post confirms FIFO eviction across clubs",
            stats={"goals": 1},
        )
        self.assertEqual(store.post_count, 3)
        # Seeded post_000008 has now been evicted; adding p7 evicts p4 (FIFO).
        with self.assertRaises(KeyError):
            store.like_post("post_000008")
        p7 = store.create_post(
            author_id="fan_01",
            club_id="football_milan_blues",
            sport="football",
            headline="Seventh post evicts fourth post in strict FIFO order",
            stats={"clean_sheet": True},
        )
        self.assertEqual(store.post_count, 3)
        with self.assertRaises(KeyError):
            store.like_post(p4.post_id)
        self.assertEqual(store.like_post(p5.post_id), (1, True))
        self.assertEqual(store.like_post(p6.post_id), (1, True))
        self.assertEqual(store.like_post(p7.post_id), (1, True))

        mumbai_posts = store.list_club_posts("cricket_mumbai_strikers", limit=10)
        self.assertEqual([p.post_id for p in mumbai_posts], [p5.post_id])

    def test_bounded_user_follow_eviction_updates_follower_count(self) -> None:
        store = build_default_club_store(max_users=2)
        club_id = "cricket_mumbai_strikers"
        base = next(c.follower_count for c in store.list_clubs("cricket") if c.club_id == club_id)

        count1, dup1, _ = store.follow_club("fan_a", club_id)
        self.assertEqual(count1, base + 1)
        self.assertFalse(dup1)

        # Repeated follow is idempotent.
        count_dup, dup2, _ = store.follow_club("fan_a", club_id)
        self.assertEqual(count_dup, base + 1)
        self.assertTrue(dup2)

        store.follow_club("fan_b", club_id)
        # Adding fan_c evicts fan_a (LRU) so live count stays capped at 2.
        count3, _, _ = store.follow_club("fan_c", club_id)
        self.assertEqual(count3, base + 2)


class TestZingSquadApi(unittest.TestCase):
    """Tests ZingSquad REST endpoints via in-memory ASGI requests."""

    def test_clubs_posts_likes_follows_and_personalized_feed(self) -> None:
        app = create_app(Settings(allow_sample_data=True))

        async def run_flow() -> None:
            async with app.router.lifespan_context(app):
                # 1. List all clubs and filter by sport.
                status, data, headers = await _asgi_request(app, "GET", "/v1/clubs")
                self.assertEqual(status, 200)
                self.assertEqual(data["total"], 6)
                self.assertIn("x-request-id", headers)
                self.assertIn("x-response-time-ms", headers)

                status, cricket, _ = await _asgi_request(app, "GET", "/v1/clubs", "sport=cricket")
                self.assertEqual(status, 200)
                self.assertTrue(all(c["sport"] == "cricket" for c in cricket["clubs"]))
                self.assertEqual(cricket["total"], 3)

                status, football, _ = await _asgi_request(app, "GET", "/v1/clubs", "sport=football")
                self.assertEqual(status, 200)
                self.assertTrue(all(c["sport"] == "football" for c in football["clubs"]))
                self.assertEqual(football["total"], 3)

                status, _, _ = await _asgi_request(app, "GET", "/v1/clubs", "sport=tennis")
                self.assertEqual(status, 422)

                # 2. Unknown fan gets popular_fallback feed deterministically.
                status, feed_before_1, feed_headers = await _asgi_request(
                    app, "GET", "/v1/feed", "user_id=new_fan_77&limit=5"
                )
                status2, feed_before_2, _ = await _asgi_request(
                    app, "GET", "/v1/feed", "user_id=new_fan_77&limit=5"
                )
                self.assertEqual(status, 200)
                self.assertEqual(status2, 200)
                self.assertEqual(feed_before_1["source"], "popular_fallback")
                self.assertEqual(feed_before_1["items"], feed_before_2["items"])
                self.assertIn("x-request-id", feed_headers)
                self.assertIn("x-response-time-ms", feed_headers)

                # 3. Create a victory-stat post and verify newest-first club listing.
                payload = json.dumps(
                    {
                        "author_id": "new_fan_77",
                        "club_id": "cricket_chennai_waves",
                        "sport": "cricket",
                        "headline": "Clutch final-over maiden seals a 4-run home win",
                        "stats": {"wickets": 2, "economy": 4.5, "clean_finish": True},
                        "tags": ["Cricket", "athlete_c05", "ATHLETE_C05", "thriller"],
                    }
                ).encode("utf-8")
                status, created, _ = await _asgi_request(app, "POST", "/v1/posts", body=payload)
                self.assertEqual(status, 201)
                post_id = created["post_id"]
                self.assertEqual(created["tags"], ["cricket", "athlete_c05", "thriller"])

                status, club_posts, _ = await _asgi_request(
                    app, "GET", "/v1/clubs/cricket_chennai_waves/posts", "limit=5"
                )
                self.assertEqual(status, 200)
                self.assertEqual(club_posts["posts"][0]["post_id"], post_id)

                # 4. Like post increments count; unknown post returns 404.
                status, liked, _ = await _asgi_request(app, "POST", f"/v1/posts/{post_id}/like")
                self.assertEqual(status, 200)
                self.assertEqual(liked["likes"], 1)

                status, _, _ = await _asgi_request(app, "POST", "/v1/posts/post_missing/like")
                self.assertEqual(status, 404)

                # 5. Follow club updates follower count and personalized feed immediately.
                follow_body = json.dumps({"user_id": "new_fan_77"}).encode("utf-8")
                status, follow1, _ = await _asgi_request(
                    app, "POST", "/v1/clubs/cricket_chennai_waves/follow", body=follow_body
                )
                self.assertEqual(status, 200)
                self.assertFalse(follow1["already_following"])
                self.assertEqual(follow1["followed_club_ids"], ["cricket_chennai_waves"])

                status, follow2, _ = await _asgi_request(
                    app, "POST", "/v1/clubs/cricket_chennai_waves/follow", body=follow_body
                )
                self.assertEqual(status, 200)
                self.assertTrue(follow2["already_following"])
                self.assertEqual(follow2["follower_count"], follow1["follower_count"])

                status, feed_after, _ = await _asgi_request(
                    app, "GET", "/v1/feed", "user_id=new_fan_77&limit=5"
                )
                self.assertEqual(status, 200)
                self.assertEqual(feed_after["source"], "personalized")
                self.assertEqual(feed_after["items"][0]["post"]["club_id"], "cricket_chennai_waves")
                self.assertEqual(feed_after["items"][0]["reason"], "followed_club")

        asyncio.run(run_flow())

    def test_post_and_route_validation_errors(self) -> None:
        app = create_app(Settings(allow_sample_data=True))

        async def run_flow() -> None:
            async with app.router.lifespan_context(app):
                # > 10 stats entries rejected.
                too_many_stats = {f"s{i}": i for i in range(11)}
                body = json.dumps(
                    {
                        "author_id": "fan_1",
                        "club_id": "cricket_mumbai_strikers",
                        "sport": "cricket",
                        "headline": "Too many stat fields should fail",
                        "stats": too_many_stats,
                    }
                ).encode("utf-8")
                status, _, _ = await _asgi_request(app, "POST", "/v1/posts", body=body)
                self.assertEqual(status, 422)

                # Non-scalar stat value rejected.
                nested_stats = json.dumps(
                    {
                        "author_id": "fan_1",
                        "club_id": "cricket_mumbai_strikers",
                        "sport": "cricket",
                        "headline": "Nested stats should fail validation",
                        "stats": {"splits": [1, 2, 3]},
                    }
                ).encode("utf-8")
                status, _, _ = await _asgi_request(app, "POST", "/v1/posts", body=nested_stats)
                self.assertEqual(status, 422)

                # Sport mismatch rejected with 400.
                mismatch = json.dumps(
                    {
                        "author_id": "fan_1",
                        "club_id": "cricket_mumbai_strikers",
                        "sport": "football",
                        "headline": "Wrong sport for club should fail",
                    }
                ).encode("utf-8")
                status, _, _ = await _asgi_request(app, "POST", "/v1/posts", body=mismatch)
                self.assertEqual(status, 400)

                # Missing club returns 404.
                missing_club = json.dumps(
                    {
                        "author_id": "fan_1",
                        "club_id": "cricket_unknown",
                        "sport": "cricket",
                        "headline": "Missing club should return 404",
                    }
                ).encode("utf-8")
                status, _, _ = await _asgi_request(app, "POST", "/v1/posts", body=missing_club)
                self.assertEqual(status, 404)

                status, _, _ = await _asgi_request(app, "GET", "/v1/clubs/cricket_unknown/posts")
                self.assertEqual(status, 404)

                status, _, _ = await _asgi_request(app, "GET", "/v1/clubs/cricket_mumbai_strikers/posts", "limit=51")
                self.assertEqual(status, 422)

                status, _, _ = await _asgi_request(
                    app,
                    "POST",
                    "/v1/clubs/cricket_unknown/follow",
                    body=json.dumps({"user_id": "fan_1"}).encode("utf-8"),
                )
                self.assertEqual(status, 404)

                status, _, _ = await _asgi_request(app, "GET", "/v1/feed", "user_id=%20%20")
                self.assertEqual(status, 400)

        asyncio.run(run_flow())

    def test_sample_data_generator_builds_cricket_football_index(self) -> None:
        script_path = Path(__file__).resolve().parents[3] / "scripts" / "generate_sample_data.py"
        spec = importlib.util.spec_from_file_location("generate_sample_data", script_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        clubs = mod.generate_clubs()
        self.assertEqual({c["sport"] for c in clubs}, {"cricket", "football"})
        posts = mod.generate_victory_posts(num_posts=12, seed=7)
        self.assertEqual(len(posts), 12)
        self.assertTrue(all(len(p["stats"]) <= 10 for p in posts))

        events = mod.generate_events(num_users=10, events_per_user=6, seed=7)
        index_data = build_index_from_records(events, max_popular=10)
        self.assertEqual(len(index_data["user_players"]), 10)
        self.assertGreater(len(index_data["popular_content"]), 0)

    def test_web_ui_served_for_browsers_and_app_route(self) -> None:
        app = create_app(Settings(allow_sample_data=True))

        async def fetch_raw(path: str, accept: str) -> tuple[int, str, str]:
            msgs: list[dict] = []

            async def receive() -> dict:
                return {"type": "http.disconnect"}

            async def send(msg: dict) -> None:
                msgs.append(msg)

            scope = {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "GET",
                "scheme": "http",
                "path": path,
                "raw_path": path.encode("utf-8"),
                "query_string": b"",
                "headers": [(b"accept", accept.encode("utf-8"))],
                "client": ("127.0.0.1", 1),
                "server": ("testserver", 80),
            }
            await app(scope, receive, send)
            start = next(m for m in msgs if m["type"] == "http.response.start")
            headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in start.get("headers", [])}
            body = b"".join(m.get("body", b"") for m in msgs if m["type"] == "http.response.body").decode("utf-8")
            return start["status"], headers.get("content-type", ""), body

        async def run() -> None:
            async with app.router.lifespan_context(app):
                st, ctype, html = await fetch_raw("/app", "text/html")
                self.assertEqual(st, 200)
                self.assertIn("text/html", ctype)
                self.assertIn("ZingSquad", html)

                st, ctype, html = await fetch_raw("/", "text/html,application/xhtml+xml")
                self.assertEqual(st, 200)
                self.assertIn("text/html", ctype)

                st, ctype, body = await fetch_raw("/", "application/json")
                self.assertEqual(st, 400)
                self.assertIn("user_id", body)

        asyncio.run(run())

    def test_media_validation_comments_polls_leaderboard_and_sport_autofill(self) -> None:
        app = create_app(Settings(allow_sample_data=True, polls_db_path=Path(":memory:")))

        async def run() -> None:
            async with app.router.lifespan_context(app):
                # fan_cricket auto-filters /v1/clubs to cricket only
                st, clubs, _ = await _asgi_request(app, "GET", "/v1/clubs", "user_id=fan_cricket")
                self.assertEqual(st, 200)
                self.assertEqual(clubs["sport_filter"], "cricket")
                self.assertTrue(all(c["sport"] == "cricket" for c in clubs["clubs"]))

                # Reject clips longer than 2 minutes (120s) and non-http(s) media URLs
                too_long = json.dumps({
                    "author_id": "fan_cricket",
                    "club_id": "cricket_mumbai_strikers",
                    "sport": "cricket",
                    "headline": "Too long clip test",
                    "media_type": "video_link",
                    "media_duration_seconds": 180,
                }).encode("utf-8")
                st, _, _ = await _asgi_request(app, "POST", "/v1/posts", body=too_long)
                self.assertEqual(st, 422)

                bad_url = json.dumps({
                    "author_id": "fan_cricket",
                    "club_id": "cricket_mumbai_strikers",
                    "sport": "cricket",
                    "headline": "Unsafe URL test",
                    "media_type": "image",
                    "media_url": "javascript:alert(1)",
                }).encode("utf-8")
                st, _, _ = await _asgi_request(app, "POST", "/v1/posts", body=bad_url)
                self.assertEqual(st, 422)

                # Valid <=120s media post succeeds
                ok_post = json.dumps({
                    "author_id": "fan_cricket",
                    "club_id": "cricket_mumbai_strikers",
                    "sport": "cricket",
                    "headline": "Stadium roar after final ball win",
                    "media_type": "video_link",
                    "media_url": "https://example.com/clip",
                    "media_duration_seconds": 90,
                    "stats": {"runs": 18},
                }).encode("utf-8")
                st, created, _ = await _asgi_request(app, "POST", "/v1/posts", body=ok_post)
                self.assertEqual(st, 201)
                self.assertEqual(created["media_duration_seconds"], 90)
                pid = created["post_id"]

                # Comments (+5 XP)
                st, cmt, _ = await _asgi_request(
                    app,
                    "POST",
                    f"/v1/posts/{pid}/comments",
                    body=json.dumps({"author_id": "fan_cricket", "body": "What a finish!"}).encode("utf-8"),
                )
                self.assertEqual(st, 201)
                st, cmt_list, _ = await _asgi_request(app, "GET", f"/v1/posts/{pid}/comments")
                self.assertEqual(st, 200)
                self.assertEqual(cmt_list["total"], 1)

                # Poll vote (+10 XP once; idempotent second vote awards 0 XP)
                st, polls, _ = await _asgi_request(app, "GET", "/v1/polls", "user_id=fan_cricket")
                self.assertEqual(st, 200)
                poll_id = polls["polls"][0]["poll_id"]
                vote_body = json.dumps({"user_id": "fan_cricket", "option_index": 0}).encode("utf-8")
                st, v1, _ = await _asgi_request(app, "POST", f"/v1/polls/{poll_id}/vote", body=vote_body)
                self.assertEqual(st, 200)
                self.assertEqual(v1["xp_awarded"], 10)
                st, v2, _ = await _asgi_request(app, "POST", f"/v1/polls/{poll_id}/vote", body=vote_body)
                self.assertEqual(st, 200)
                self.assertTrue(v2["already_voted"])
                self.assertEqual(v2["xp_awarded"], 0)

                # Leaderboard reflects live Zing Coins (5 seeded comment + 20 post + 5 comment + 10 vote = 40)
                st, lb, _ = await _asgi_request(app, "GET", "/v1/leaderboard", "sport=cricket&limit=10")
                self.assertEqual(st, 200)
                entry = next(e for e in lb["entries"] if e["user_id"] == "fan_cricket")
                self.assertEqual(entry["xp"], 40)

                # Unique view anti-gaming: self-view ignored, duplicate ignored, distinct viewer counted
                st, self_v, _ = await _asgi_request(
                    app, "POST", f"/v1/posts/{pid}/view",
                    body=json.dumps({"viewer_id": "fan_cricket"}).encode("utf-8"),
                )
                self.assertEqual(st, 200)
                self.assertFalse(self_v["counted"])

                for vid in ("viewer_a", "viewer_a", "viewer_b", "viewer_c", "viewer_d"):
                    st, vres, _ = await _asgi_request(
                        app, "POST", f"/v1/posts/{pid}/view",
                        body=json.dumps({"viewer_id": vid}).encode("utf-8"),
                    )
                    self.assertEqual(st, 200)
                self.assertEqual(vres["unique_views"], 4)

                # Profile wallet includes sqrt(4)*10 = 20 view coins -> total 60 Zing Coins
                st, wallet, _ = await _asgi_request(app, "GET", "/v1/profile/fan_cricket")
                self.assertEqual(st, 200)
                self.assertEqual(wallet["unique_views_received"], 4)
                self.assertEqual(wallet["view_coins"], 20)
                self.assertEqual(wallet["arena_coins"], 60)
                self.assertEqual(wallet["next_reward_name"], "Digital Club Crest")
                self.assertEqual(len(wallet["tiers"]), 3)

                # Fixture metadata, closed-poll 409 lock, and 24h TTL purge preserving Zing Coins
                st, all_polls, _ = await _asgi_request(app, "GET", "/v1/polls")
                self.assertEqual(st, 200)
                ended_poll = next(p for p in all_polls["polls"] if p["poll_id"] == "poll_football_motm")
                self.assertEqual(ended_poll["match_status"], "ended")
                self.assertFalse(ended_poll["is_open"])
                self.assertTrue(ended_poll["raw_votes_purged"])
                self.assertTrue(ended_poll["team_a"] and ended_poll["team_b"] and ended_poll["venue"])

                st, _, _ = await _asgi_request(
                    app,
                    "POST",
                    "/v1/polls/poll_football_motm/vote",
                    body=json.dumps({"user_id": "fan_football", "option_index": 0}).encode("utf-8"),
                )
                self.assertEqual(st, 409)

                # Durable vote ledger preserved fan_football's vote coin even after startup purge
                st, fb_wallet, _ = await _asgi_request(app, "GET", "/v1/profile/fan_football")
                self.assertEqual(st, 200)
                self.assertEqual(fb_wallet["poll_coins"], 10)

                # Unfollow club decrements follower count and is idempotent
                st, f_res, _ = await _asgi_request(
                    app, "POST", "/v1/clubs/cricket_mumbai_strikers/follow",
                    body=json.dumps({"user_id": "fan_toggle"}).encode("utf-8"),
                )
                self.assertEqual(st, 200)
                self.assertIn("cricket_mumbai_strikers", f_res["followed_club_ids"])
                followed_count = f_res["follower_count"]

                st, u_res, _ = await _asgi_request(
                    app, "DELETE", "/v1/clubs/cricket_mumbai_strikers/follow", "user_id=fan_toggle"
                )
                self.assertEqual(st, 200)
                self.assertEqual(u_res["follower_count"], followed_count - 1)
                self.assertNotIn("cricket_mumbai_strikers", u_res["followed_club_ids"])

                st, u_again, _ = await _asgi_request(
                    app, "DELETE", "/v1/clubs/cricket_mumbai_strikers/follow", "user_id=fan_toggle"
                )
                self.assertEqual(st, 200)
                self.assertEqual(u_again["follower_count"], followed_count - 1)

        asyncio.run(run())

    def test_sqlite_poll_store_toss_lock_and_ttl_purge(self) -> None:
        from datetime import datetime, timedelta, timezone
        from recommendation_api.poll_store import SqlitePollStore

        store = SqlitePollStore(":memory:")
        try:
            polls = store.list_polls()
            pre_match = next(p for p in polls if p.poll_id == "poll_cricket_powerplay")
            starts_dt = datetime.fromisoformat(pre_match.match_starts_at.replace("Z", "+00:00"))
            # Voting right after toss/start is rejected
            with self.assertRaises(PermissionError):
                store.vote_poll(pre_match.poll_id, "late_fan", 0, now=starts_dt + timedelta(seconds=1))
            # Voting before toss succeeds and persists summary + durable credit
            snap, dup = store.vote_poll(pre_match.poll_id, "early_fan", 1, now=starts_dt - timedelta(minutes=5))
            self.assertFalse(dup)
            self.assertEqual(snap.user_vote, 1)
            # 24h after match end, raw vote rows are purged while totals & ledger survive
            ends_dt = datetime.fromisoformat(pre_match.match_ends_at.replace("Z", "+00:00"))
            purged, deleted = store.purge_expired_votes(now=ends_dt + timedelta(hours=25))
            self.assertGreaterEqual(purged, 1)
            self.assertGreaterEqual(deleted, 1)
            self.assertEqual(store.user_vote_counts()["early_fan"], 1)
            after = next(p for p in store.list_polls() if p.poll_id == pre_match.poll_id)
            self.assertTrue(after.raw_votes_purged)
            self.assertEqual(after.total_votes, snap.total_votes)
        finally:
            store.close()

    def test_24h_stories_create_react_and_expire(self) -> None:
        from datetime import datetime, timedelta, timezone
        from recommendation_api.engagement_store import EngagementStore

        app = create_app(Settings(allow_sample_data=True, polls_db_path=Path(":memory:")))

        async def run() -> None:
            async with app.router.lifespan_context(app):
                st, initial, _ = await _asgi_request(app, "GET", "/v1/stories", "sport=cricket")
                self.assertEqual(st, 200)
                self.assertGreaterEqual(initial["total"], 2)

                st, created, _ = await _asgi_request(
                    app,
                    "POST",
                    "/v1/stories",
                    body=json.dumps({
                        "author_id": "fan_cricket",
                        "club_id": "cricket_mumbai_strikers",
                        "sport": "cricket",
                        "caption": "Match day hype from the north stand!",
                    }).encode("utf-8"),
                )
                self.assertEqual(st, 201)
                sid = created["story_id"]

                st, reacted, _ = await _asgi_request(
                    app,
                    "POST",
                    f"/v1/stories/{sid}/react",
                    body=json.dumps({"reaction": "zing", "user_id": "fan_cricket"}).encode("utf-8"),
                )
                self.assertEqual(st, 200)
                self.assertEqual(reacted["reactions"]["zing"], 1)
                self.assertIn("zing", reacted["user_reactions"])

                # Clicking the same reaction a second time unticks it back to 0
                st, unreacted, _ = await _asgi_request(
                    app,
                    "POST",
                    f"/v1/stories/{sid}/react",
                    body=json.dumps({"reaction": "zing", "user_id": "fan_cricket"}).encode("utf-8"),
                )
                self.assertEqual(st, 200)
                self.assertEqual(unreacted["reactions"]["zing"], 0)
                self.assertNotIn("zing", unreacted["user_reactions"])

                # Post like toggles cleanly per user_id
                st, l1, _ = await _asgi_request(app, "POST", "/v1/posts/post_000001/like", "user_id=fan_cricket", b"{}")
                self.assertEqual(st, 200)
                self.assertTrue(l1["liked"])
                st, l2, _ = await _asgi_request(app, "POST", "/v1/posts/post_000001/like", "user_id=fan_cricket", b"{}")
                self.assertEqual(st, 200)
                self.assertFalse(l2["liked"])
                self.assertEqual(l2["likes"], l1["likes"] - 1)

                st, _, _ = await _asgi_request(
                    app,
                    "POST",
                    f"/v1/stories/{sid}/react",
                    body=json.dumps({"reaction": "invalid"}).encode("utf-8"),
                )
                self.assertEqual(st, 422)

        asyncio.run(run())

        # Direct TTL expiry check (>24h old stories auto-pruned)
        es = EngagementStore(polls=())
        old = datetime.now(timezone.utc) - timedelta(hours=25)
        es.add_story(author_id="u1", club_id="c1", sport="cricket", caption="Expired story", created_at=old)
        self.assertEqual(es.list_active_stories(), [])

    def test_squad_rooms_create_join_and_shareable_receipt(self) -> None:
        app = create_app(Settings(allow_sample_data=True, polls_db_path=Path(":memory:")))

        async def run() -> None:
            async with app.router.lifespan_context(app):
                # Seeded rooms present and match calls use phase kinds (no "live" clutter)
                st, polls, _ = await _asgi_request(app, "GET", "/v1/polls")
                self.assertEqual(st, 200)
                kinds = {p["poll_kind"] for p in polls["polls"]}
                self.assertTrue(kinds.issubset({"pre_match", "break", "post_match"}))

                # Create a creator-hosted Squad Room with YouTube link
                st, room, _ = await _asgi_request(
                    app,
                    "POST",
                    "/v1/squads",
                    body=json.dumps({
                        "name": "Yorker Watch Party",
                        "sport": "cricket",
                        "owner_id": "creator_demo",
                        "host_type": "creator",
                        "youtube_url": "https://www.youtube.com/@demo",
                    }).encode("utf-8"),
                )
                self.assertEqual(st, 201)
                self.assertEqual(len(room["invite_code"]), 6)
                code = room["invite_code"]
                room_id = room["room_id"]

                # Join via invite code (idempotent)
                join_body = json.dumps({"invite_code": code, "user_id": "fan_new"}).encode("utf-8")
                st, j1, _ = await _asgi_request(app, "POST", "/v1/squads/join", body=join_body)
                self.assertEqual(st, 200)
                self.assertEqual(j1["member_count"], 2)
                st, j2, _ = await _asgi_request(app, "POST", "/v1/squads/join", body=join_body)
                self.assertEqual(st, 200)
                self.assertEqual(j2["member_count"], 2)

                # Invalid invite code returns 404
                st, _, _ = await _asgi_request(
                    app, "POST", "/v1/squads/join",
                    body=json.dumps({"invite_code": "ZZZZZZ", "user_id": "fan_new"}).encode("utf-8"),
                )
                self.assertEqual(st, 404)

                # Shareable receipt card includes room metadata & free-to-play disclaimer
                st, receipt, _ = await _asgi_request(app, "GET", f"/v1/squads/{room_id}/receipt")
                self.assertEqual(st, 200)
                self.assertEqual(receipt["invite_code"], code)
                self.assertIn("zero betting", receipt["share_text"].lower())

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
