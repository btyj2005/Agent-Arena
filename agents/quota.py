"""A small shared inference allowance for a single running Arena server."""
from collections import deque
from threading import Lock
from time import monotonic


class SharedLimitReached(Exception):
    """The public allowance cannot cover the next request."""


class SharedBudget:
    """Track only server timestamps and temporary, random session identifiers."""

    def __init__(self, *, per_minute=30, per_day=480, per_session_hour=128, clock=monotonic):
        self.per_minute = per_minute
        self.per_day = per_day
        self.per_session_hour = per_session_hour
        self._clock = clock
        self._uses = deque()
        self._lock = Lock()

    def reserve(self, session: str, count: int = 1) -> None:
        """Check and debit all windows atomically, including failed attempts."""
        if count not in (1, 2):
            raise ValueError("Reserve one request or a pair of opening requests.")
        with self._lock:
            now = self._clock()
            while self._uses and self._uses[0][0] <= now - 86400:
                self._uses.popleft()
            if (len(self._uses) + count > self.per_day
                    or sum(at > now - 60 for at, _ in self._uses) + count > self.per_minute
                    or sum(at > now - 3600 and who == session for at, who in self._uses)
                    + count > self.per_session_hour):
                raise SharedLimitReached()
            self._uses.extend([(now, session)] * count)
