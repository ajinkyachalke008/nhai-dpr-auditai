"""Authentication routes (/api/v1/auth/*)."""

from __future__ import annotations

import uuid

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import Settings
from ...core.schemas import LoginRequest, TokenResponse
from ...db.models import User
from ...security import (
    UserContext,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from ..deps import get_app_settings, get_current_user, get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    user = (await db.execute(select(User).where(User.email == body.email.lower().strip()))).scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    access = create_access_token(user.user_id, user.email, user.full_name, user.global_role, settings=settings)
    refresh = create_refresh_token(user.user_id, settings=settings)
    response.set_cookie(
        key="dpr_refresh",
        value=refresh,
        httponly=True,
        samesite="lax",
        max_age=settings.refresh_token_days * 86400,
    )
    return TokenResponse(
        access_token=access,
        expires_in=settings.access_token_minutes * 60,
        user={
            "user_id": str(user.user_id),
            "email": user.email,
            "full_name": user.full_name,
            "global_role": user.global_role,
        },
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    dpr_refresh: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    if not dpr_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh cookie")
    try:
        payload = decode_token(dpr_refresh, expected_type="refresh", settings=settings)
        uid = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

    user = (await db.execute(select(User).where(User.user_id == uid, User.is_active.is_(True)))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not active")
    access = create_access_token(user.user_id, user.email, user.full_name, user.global_role, settings=settings)
    return TokenResponse(
        access_token=access,
        expires_in=settings.access_token_minutes * 60,
        user={
            "user_id": str(user.user_id),
            "email": user.email,
            "full_name": user.full_name,
            "global_role": user.global_role,
        },
    )


@router.get("/me")
async def get_me(user: UserContext = Depends(get_current_user)) -> dict:
    return {
        "user_id": str(user.user_id),
        "email": user.email,
        "full_name": user.full_name,
        "global_role": user.global_role,
    }
