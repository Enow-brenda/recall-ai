import time

from app.core.exceptions import TooManyRequestsError


class RateLimiter:
    """In-memory sliding window per key (here: client IP). Resets on restart."""

    def __init__(self, maxRequests: int, windowSeconds: int):
        self.maxRequests = maxRequests
        self.windowSeconds = windowSeconds
        self._timestamps: dict[str, list[float]] = {}

    def check(self, key: str) -> None:
        now = time.time()
        recent = [stamp for stamp in self._timestamps.get(key, []) if stamp > now - self.windowSeconds]
        if len(recent) >= self.maxRequests:
            raise TooManyRequestsError()
        recent.append(now)
        self._timestamps[key] = recent
