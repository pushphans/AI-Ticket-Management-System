"""Simple in-memory sliding-window rate limiter.

Per (client IP, endpoint) buckets. Good enough for a single-instance dev/portfolio
deployment; swap for Redis-backed limiter if we ever run multiple workers.
"""

import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.exceptions import RateLimited

# limit strings: "<count>/<window>" with window in seconds/minutes/hours
_WINDOW_SECONDS = {"second": 1, "minute": 60, "hour": 3600}


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: str) -> None:
        count, window = limit.split("/")
        limit_n = int(count)
        window_s = _WINDOW_SECONDS[window]

        now = time.monotonic()
        bucket = self._hits[key]
        # drop hits outside the window
        while bucket and now - bucket[0] > window_s:
            bucket.popleft()

        if len(bucket) >= limit_n:
            retry_after = int(window_s - (now - bucket[0])) + 1
            raise RateLimited(
                f"Too many requests. Try again in {retry_after} seconds.",
                retry_after=retry_after,
            )
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()


limiter = RateLimiter()


def rate_limit(limit: str):
    """Dependency factory: @dependency Depends(rate_limit("10/minute"))."""

    async def checker(request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        key = f"{ip}:{request.url.path}"
        limiter.check(key, limit)

    return checker
