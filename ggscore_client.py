from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx

RETRYABLE_STATUSES = frozenset({408, 500, 502, 503, 504})


@dataclass(frozen=True)
class APIResponse:
    body: Any
    stale: bool = False


class GGScoreError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after: float | None = None,
        transient: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after
        self.transient = transient


def _retry_after(response: httpx.Response) -> float | None:
    try:
        value = float(response.headers.get("Retry-After", ""))
    except ValueError:
        return None
    return value if value >= 0 else None


def _wait_description(seconds: float | None) -> str:
    if seconds is None:
        return "after the current quota window resets"
    if seconds < 120:
        return f"in about {int(seconds + 0.999)} seconds"
    return f"in about {int(seconds / 60 + 0.999)} minutes"


def _response_detail(response: httpx.Response, body: Any) -> str:
    if isinstance(body, dict):
        detail = body.get("detail") or body.get("message")
        if isinstance(detail, dict):
            detail = detail.get("message")
        if detail:
            return str(detail)
    return response.reason_phrase


class GGScoreClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.ggscore.net",
        cache_ttl: float = 120.0,
        max_retries: int = 2,
        timeout: float = 20.0,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.cache_ttl = max(0.0, cache_ttl)
        self.max_retries = max(0, max_retries)
        self.timeout = timeout
        self.transport = transport
        self.sleep = sleep
        self.clock = clock
        self.cache: dict[str, tuple[float, Any]] = {}

    async def get(self, path: str, params: dict[str, Any]) -> APIResponse:
        if not self.api_key:
            raise GGScoreError("CS2_MATCH_API_KEY is not set")
        url = f"{self.base_url}{path}"
        cache_key = str(httpx.URL(url, params=params))
        cached = self.cache.get(cache_key)
        if cached and self.clock() - cached[0] < self.cache_ttl:
            return APIResponse(cached[1])

        last_error: GGScoreError | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(
                    timeout=self.timeout,
                    transport=self.transport,
                ) as client:
                    response = await client.get(
                        url,
                        params=params,
                        headers={"X-API-Key": self.api_key, "Accept": "application/json"},
                    )
                body = response.json()
                if response.is_success:
                    self.cache[cache_key] = (self.clock(), body)
                    return APIResponse(body)
                retry_after = _retry_after(response)
                if response.status_code == 401:
                    raise GGScoreError(
                        "GGScore authentication failed (401); check CS2_MATCH_API_KEY.",
                        status_code=401,
                    )
                if response.status_code == 429:
                    raise GGScoreError(
                        "GGScore daily quota reached (429); retry "
                        f"{_wait_description(retry_after)}. Increase CACHE_TTL_SECONDS "
                        "or upgrade at https://ggscore.net/pricing.",
                        status_code=429,
                        retry_after=retry_after,
                    )
                last_error = GGScoreError(
                    f"GGScore API {response.status_code}: {_response_detail(response, body)}",
                    status_code=response.status_code,
                    retry_after=retry_after,
                    transient=response.status_code in RETRYABLE_STATUSES,
                )
            except httpx.TransportError as error:
                last_error = GGScoreError(
                    f"GGScore network request failed: {error}",
                    transient=True,
                )

            if not last_error.transient:
                raise last_error
            if attempt < self.max_retries:
                delay = (
                    0.25 * 2**attempt
                    if last_error.retry_after is None
                    else last_error.retry_after
                )
                await self.sleep(min(delay, 5.0))

        if cached:
            return APIResponse(cached[1], stale=True)
        raise last_error or GGScoreError("GGScore request failed")
