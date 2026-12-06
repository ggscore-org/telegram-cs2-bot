import unittest

import httpx

from bot import format_played, format_upcoming
from ggscore_client import GGScoreClient, GGScoreError

FIXTURE = {
    "data": [
        {
            "id": "9d8b2c30-0000-4000-8000-000000000001",
            "team_won": {"title": "Natus Vincere"},
            "team_lose": {"title": "FaZe Clan"},
            "score_won": 2,
            "score_lose": 1,
            "event": {"title": "IEM Cologne"},
            "played_at": "2026-12-05T18:30:00Z",
        }
    ],
    "meta": {"page": 1, "pages": 1, "total": 1, "limit": 5},
}


async def no_sleep(_delay: float) -> None:
    return None


class GGScoreClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_caches_by_complete_request_url(self) -> None:
        calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            self.assertEqual(request.headers["X-API-Key"], "test-key")
            return httpx.Response(200, json=FIXTURE)

        client = GGScoreClient(
            "test-key",
            transport=httpx.MockTransport(handler),
            sleep=no_sleep,
        )
        first = await client.get("/api/v2/matches", {"page": 1, "limit": 5})
        fresh = await client.get("/api/v2/matches", {"page": 1, "limit": 5})
        await client.get("/api/v2/matches", {"page": 1, "limit": 10})

        self.assertEqual(first.body, FIXTURE)
        self.assertFalse(fresh.stale)
        self.assertEqual(calls, 2)

    async def test_daily_quota_is_not_retried(self) -> None:
        calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(
                429,
                json={"detail": "Daily request limit exceeded"},
                headers={"Retry-After": "3600"},
            )

        client = GGScoreClient(
            "test-key",
            transport=httpx.MockTransport(handler),
            sleep=no_sleep,
        )
        with self.assertRaises(GGScoreError) as caught:
            await client.get("/api/v2/matches", {})

        self.assertEqual(caught.exception.status_code, 429)
        self.assertEqual(caught.exception.retry_after, 3600)
        self.assertIn("60 minutes", str(caught.exception))
        self.assertEqual(calls, 1)

    async def test_retries_transient_failure(self) -> None:
        calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            if calls == 1:
                return httpx.Response(503, json={"detail": "Unavailable"})
            return httpx.Response(200, json=FIXTURE)

        client = GGScoreClient(
            "test-key",
            transport=httpx.MockTransport(handler),
            sleep=no_sleep,
        )
        result = await client.get("/api/v2/matches", {})

        self.assertFalse(result.stale)
        self.assertEqual(result.body, FIXTURE)
        self.assertEqual(calls, 2)

    async def test_returns_stale_cache_after_transient_retries(self) -> None:
        calls = 0
        now = 0.0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            if calls == 1:
                return httpx.Response(200, json=FIXTURE)
            return httpx.Response(503, json={"detail": "Unavailable"})

        client = GGScoreClient(
            "test-key",
            cache_ttl=100,
            max_retries=1,
            transport=httpx.MockTransport(handler),
            sleep=no_sleep,
            clock=lambda: now,
        )
        await client.get("/api/v2/matches", {})
        now = 1000.0
        result = await client.get("/api/v2/matches", {})

        self.assertTrue(result.stale)
        self.assertEqual(result.body, FIXTURE)
        self.assertEqual(calls, 3)


class FormattingTests(unittest.TestCase):
    def test_played_output(self) -> None:
        self.assertEqual(
            format_played(FIXTURE),
            "Recent CS2 results:\n"
            "• Natus Vincere 2:1 FaZe Clan — IEM Cologne · 2026-12-05",
        )

    def test_upcoming_output(self) -> None:
        body = {
            "data": [
                {
                    "team1": {"title": "Natus Vincere"},
                    "team2": {"title": "FaZe Clan"},
                    "play_at": "2026-12-07T18:30:00Z",
                    "event": {"title": "IEM Cologne"},
                }
            ]
        }
        self.assertEqual(
            format_upcoming(body),
            "Upcoming CS2 fixtures:\n"
            "• 2026-12-07 18:30 — Natus Vincere vs FaZe Clan — IEM Cologne",
        )


if __name__ == "__main__":
    unittest.main()
