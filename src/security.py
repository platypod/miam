"""Passwords, random tokens, and a small sign-in rate limit."""

import hashlib
import secrets
import time
from collections import defaultdict, deque

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()
# Checked when the email is unknown, so both cases take the same time.
_DUMMY = _hasher.hash(secrets.token_hex(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def check_password(stored: str | None, password: str) -> bool:
    try:
        _hasher.verify(stored or _DUMMY, password)
        return stored is not None
    except (VerificationError, InvalidHashError):
        return False


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> bytes:
    """Tokens are random, so a plain hash is enough; the database never holds them."""
    return hashlib.sha256(token.encode()).digest()


class RateLimit:
    """At most `limit` failures per key in `window` seconds. In memory: one process."""

    def __init__(self, limit: int, window: int):
        self.limit, self.window = limit, window
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def blocked(self, key: str) -> bool:
        hits, now = self._hits[key], time.monotonic()
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if not hits:
            del self._hits[key]
            return False
        return len(hits) >= self.limit

    def hit(self, key: str) -> None:
        # Emails tried once and never again must not pile up.
        if len(self._hits) >= 10_000:
            now = time.monotonic()
            self._hits = defaultdict(deque, {k: v for k, v in self._hits.items() if now - v[-1] <= self.window})
        self._hits[key].append(time.monotonic())

    def clear(self, key: str) -> None:
        self._hits.pop(key, None)
