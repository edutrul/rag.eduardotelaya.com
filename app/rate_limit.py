"""A small in-memory rate limit per visitor. It assumes a single server process."""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

WINDOW_SECONDS = 60


class RateLimit:
    """FastAPI dependency that allows a number of requests per minute from each IP."""

    def __init__(self, requests_per_minute: int):
        self.limit = requests_per_minute
        self.requests: defaultdict[str, deque[float]] = defaultdict(deque)

    async def __call__(self, request: Request) -> None:
        now = time.monotonic()
        self._forget_old_requests(now)
        recent = self.requests[request.client.host]
        if len(recent) >= self.limit:
            raise HTTPException(429, "Too many requests. Please wait a minute.")
        recent.append(now)

    def _forget_old_requests(self, now: float) -> None:
        for ip, times in list(self.requests.items()):
            while times and now - times[0] > WINDOW_SECONDS:
                times.popleft()
            if not times:
                del self.requests[ip]
