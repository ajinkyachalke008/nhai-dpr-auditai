"""Local-first authentication: Argon2id password hashing and JWT access/refresh tokens."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from ..config import Settings, get_settings

_HASHER = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)

VALID_ROLES = ("admin", "reviewing_officer", "reviewer", "auditor")


@dataclass(frozen=True)
class UserContext:
    user_id: uuid.UUID
    email: str
    full_name: str
    global_role: str


def hash_password(plain: str) -> str:
    if len(plain) < 8:
        raise ValueError("Password must be at least 8 characters")
    return _HASHER.hash(plain)


def verify_password(plain: str, password_hash: str) -> bool:
    try:
        return _HASHER.verify(password_hash, plain)
    except VerifyMismatchError:
        return False


def create_access_token(
    user_id: uuid.UUID,
    email: str,
    full_name: str,
    global_role: str,
    settings: Optional[Settings] = None,
) -> str:
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "full_name": full_name,
        "role": global_role,
        "typ": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=cfg.access_token_minutes)).timestamp()),
    }
    return jwt.encode(payload, cfg.jwt_secret, algorithm=cfg.jwt_algorithm)


def create_refresh_token(user_id: uuid.UUID, settings: Optional[Settings] = None) -> str:
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "typ": "refresh",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=cfg.refresh_token_days)).timestamp()),
    }
    return jwt.encode(payload, cfg.jwt_secret, algorithm=cfg.jwt_algorithm)


def decode_token(token: str, expected_type: str = "access", settings: Optional[Settings] = None) -> dict[str, Any]:
    cfg = settings or get_settings()
    payload = jwt.decode(token, cfg.jwt_secret, algorithms=[cfg.jwt_algorithm])
    if payload.get("typ") != expected_type:
        raise jwt.InvalidTokenError(f"Expected {expected_type} token")
    return payload
