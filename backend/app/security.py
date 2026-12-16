"""Secrets, encryption and rate limits."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections import defaultdict, deque
from threading import Lock

from cryptography.fernet import Fernet

from .config import ROOT, settings


def _key() -> bytes:
    if settings.encryption_key:
        if settings.production and len(settings.encryption_key) < 32:
            raise RuntimeError("ENCRYPTION_KEY must be at least 32 random characters.")
        return base64.urlsafe_b64encode(hashlib.sha256(settings.encryption_key.encode()).digest())
    if settings.production:
        raise RuntimeError("Set ENCRYPTION_KEY in production. See .env.example.")
    path = ROOT / ".dev-encryption-key"
    if not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(Fernet.generate_key())
    return path.read_bytes()


_fernet = Fernet(_key())


def seal(value: dict) -> bytes:
    return _fernet.encrypt(json.dumps(value, ensure_ascii=False).encode())


def unseal(blob: bytes) -> dict:
    return json.loads(_fernet.decrypt(blob))


def new_token() -> str:
    return secrets.token_urlsafe(24)


def hash_token(token: str) -> str:
    """Tokens are long and random, so a plain hash is enough. The database never holds the token."""
    return hashlib.sha256(token.encode()).hexdigest()


def hash_pin(pin: str) -> str:
    salt = secrets.token_bytes(16)
    return salt.hex() + ":" + _scrypt(pin, salt).hex()


def pin_matches(pin: str, stored: str) -> bool:
    salt, digest = stored.split(":")
    return hmac.compare_digest(_scrypt(pin, bytes.fromhex(salt)).hex(), digest)


def _scrypt(pin: str, salt: bytes) -> bytes:
    return hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)


class RateLimiter:
    """Sliding one-minute window per caller, in memory. Use a shared store if you run several servers."""

    def __init__(self, limit: int):
        self.limit = limit
        self._calls: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, caller: str) -> bool:
        now = time.monotonic()
        with self._lock:
            if len(self._calls) > 10_000:
                self._calls = defaultdict(deque, {k: v for k, v in self._calls.items() if v and v[-1] > now - 60})
            calls = self._calls[caller]
            while calls and calls[0] < now - 60:
                calls.popleft()
            if len(calls) >= self.limit:
                return False
            calls.append(now)
            return True
