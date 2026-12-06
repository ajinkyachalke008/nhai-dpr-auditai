"""FastAPI dependencies: JWT auth, project RBAC scoping, and Vault access."""

from __future__ import annotations

import uuid
from typing import AsyncGenerator

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..config import Settings, get_settings
from ..db.models import Project
from ..db.session import get_scoped_db
from ..security import UserContext, VaultService, decode_token, resolve_project_role

_BEARER = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    return getattr(request.app.state, "settings", None) or get_settings()


def get_session_maker(request: Request) -> async_sessionmaker[AsyncSession]:
    return request.app.state.session_maker


def get_vault(settings: Settings = Depends(get_app_settings)) -> VaultService:
    return VaultService(vault_root=settings.vault_root, kek=settings.kek_bytes())


async def get_db(
    maker: async_sessionmaker[AsyncSession] = Depends(get_session_maker),
) -> AsyncGenerator[AsyncSession, None]:
    async with get_scoped_db(maker) as session:
        yield session


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_BEARER),
    settings: Settings = Depends(get_app_settings),
) -> UserContext:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    try:
        payload = decode_token(creds.credentials, expected_type="access", settings=settings)
        return UserContext(
            user_id=uuid.UUID(payload["sub"]),
            email=str(payload["email"]),
            full_name=str(payload["full_name"]),
            global_role=str(payload["role"]),
        )
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc


async def get_project_scope(
    pid: uuid.UUID,
    user: UserContext = Depends(get_current_user),
    maker: async_sessionmaker[AsyncSession] = Depends(get_session_maker),
) -> AsyncGenerator[tuple[AsyncSession, Project, str, UserContext], None]:
    async with get_scoped_db(maker, project_id=pid, user_id=user.user_id) as db:
        project, eff_role = await resolve_project_role(db, pid, user)
        yield db, project, eff_role, user
