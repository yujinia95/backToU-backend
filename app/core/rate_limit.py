"""Limits how often the same person can send a request.

Counts are kept in memory. That works because the app runs one worker, and
they start over when the server restarts.
"""

from math import ceil
from threading import Lock
from time import monotonic

from app.core.constants import (
    LOGIN_LIMIT,
    LOGIN_WINDOW_SECONDS,
    PHOTO_LIMIT,
    PHOTO_WINDOW_SECONDS,
    POST_LIMIT,
    POST_WINDOW_SECONDS,
    SIGNUP_LIMIT,
    SIGNUP_WINDOW_SECONDS,
)


class RateLimiter:
    """Allows each key a set number of requests within a time window."""

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        # key -> times of its allowed requests, oldest first
        self.requests: dict[str, list[float]] = {}
        self.last_cleanup = monotonic()
        # Routes run in separate threads, so only one may count at a time.
        self.lock = Lock()

    def hit(self, key: str) -> int:
        """
        Count a request for this key.

        Return 0 when it is allowed, or how many seconds to wait when it is not.
        Blocked requests are not counted, so retrying does not extend the wait.
        """
        with self.lock:
            now = monotonic()
            window_start = now - self.window_seconds
            self._remove_old_keys(now, window_start)

            recent = [time for time in self.requests.get(key, []) if time > window_start]

            if len(recent) >= self.limit:
                return ceil(recent[0] - window_start)

            self.requests[key] = recent + [now]
            return 0

    def _remove_old_keys(self, now: float, window_start: float) -> None:
        """Once per window, forget keys with no recent requests to free memory."""
        if self.last_cleanup > window_start:
            return

        self.requests = {
            key: times for key, times in self.requests.items() if times[-1] > window_start
        }
        self.last_cleanup = now


# One shared limiter per action for the whole app.
login_limiter = RateLimiter(LOGIN_LIMIT, LOGIN_WINDOW_SECONDS)
signup_limiter = RateLimiter(SIGNUP_LIMIT, SIGNUP_WINDOW_SECONDS)
post_limiter = RateLimiter(POST_LIMIT, POST_WINDOW_SECONDS)
photo_limiter = RateLimiter(PHOTO_LIMIT, PHOTO_WINDOW_SECONDS)
