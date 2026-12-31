"""Lightweight in-memory sliding-window per-IP rate limiter for write/compute endpoints."""

from __future__ import annotations

import math
import re
import threading
import time
from collections import deque

RATE_LIMITED_EXACT_PATHS = frozenset(
    {
        "/api/rag/query",
        "/api/webhooks/sign-demo",
        "/api/webhooks/ingest",
    }
)
RATE_LIMITED_REPLAY_RE = re.compile(r"^/api/webhooks/deliveries/[^/]+/replay$")

WINDOW_SECONDS = 60.0
MAX_TRACKED_IPS = 4096


def is_rate_limited_path(path: str) -> bool:
    return path in RATE_LIMITED_EXACT_PATHS or bool(RATE_LIMITED_REPLAY_RE.match(path))


class SlidingWindowRateLimiter:
    """Thread-safe per-IP sliding-window rate limiter (requests per 60 seconds)."""

    def __init__(self, window_seconds: float = WINDOW_SECONDS, max_tracked_ips: int = MAX_TRACKED_IPS) -> None:
        self._window = window_seconds
        self._max_ips = max_tracked_ips
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def check(self, client_ip: str, limit: int, now: float | None = None) -> tuple[bool, int]:
        """Record a request for `client_ip`. Returns `(allowed, retry_after_seconds)`."""
        if limit <= 0:
            return True, 0
        ts = time.monotonic() if now is None else now
        cutoff = ts - self._window
        with self._lock:
            dq = self._hits.get(client_ip)
            if dq is None:
                if len(self._hits) >= self._max_ips:
                    self._prune_expired_locked(cutoff)
                if len(self._hits) >= self._max_ips:
                    # Evict the oldest bucket if still at capacity.
                    oldest_key = next(iter(self._hits))
                    del self._hits[oldest_key]
                dq = deque()
                self._hits[client_ip] = dq
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, math.ceil(self._window - (ts - dq[0])))
                return False, retry_after
            dq.append(ts)
            return True, 0

    def _prune_expired_locked(self, cutoff: float) -> None:
        stale = [ip for ip, dq in self._hits.items() if not dq or dq[-1] <= cutoff]
        for ip in stale:
            del self._hits[ip]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()
