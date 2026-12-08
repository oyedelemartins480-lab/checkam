"""Tiny in-memory rate limiter.

Good enough for one server instance. When you run several instances, swap it for
Redis (e.g. Upstash free tier) - the interface is deliberately small to make that easy.
Saved verdicts live in the database (app/verdict_store.py), so they survive restarts."""
import time
from collections import deque
from threading import Lock


class RateLimiter:
    """Sliding window: at most `limit` hits per `window` seconds per key."""

    def __init__(self, window: int = 60):
        self.window = window
        self._hits: dict[str, deque] = {}
        self._lock = Lock()

    def allow(self, key: str, limit: int) -> bool:
        now = time.time()
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and q[0] <= now - self.window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            if len(self._hits) > 100_000:
                self._hits.clear()
            return True
