"""Authentication, Argon2id password hashing, JWT tokens, and login rate limiting."""

import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from backend.app.core.config import get_settings

_password_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    """Hash a password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    """Create a short-lived signed JWT containing only the subject (no client-trusted roles)."""
    settings = get_settings()
    expire_delta = timedelta(
        minutes=expires_minutes if expires_minutes is not None else settings.jwt_expire_minutes
    )
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + expire_delta,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a signed JWT; raises jwt.PyJWTError on invalid/expired tokens."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )


class LoginRateLimiter:
    """In-memory sliding-window rate limiter for login attempts."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str, now: float) -> None:
        cutoff = now - self.window_seconds
        queue = self._attempts[key]
        while queue and queue[0] < cutoff:
            queue.popleft()

    def is_allowed(self, key: str) -> bool:
        """Return True if key is under the failed-attempt threshold."""
        now = time.monotonic()
        self._prune(key, now)
        return len(self._attempts[key]) < self.max_attempts

    def record_failure(self, key: str) -> None:
        """Record a failed login attempt."""
        now = time.monotonic()
        self._prune(key, now)
        self._attempts[key].append(now)

    def reset(self, key: str) -> None:
        """Clear recorded failures on successful login."""
        self._attempts.pop(key, None)


login_rate_limiter = LoginRateLimiter()
