"""RBAC guards and per-project membership resolution."""

from __future__ import annotations

import uuid
from typing import Iterable, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Project, ProjectMembership
from .auth import UserContext

ROLE_RANK = {
    "auditor": 1,
    "reviewer": 2,
    "reviewing_officer": 3,
    "admin": 4,
}


def require_role(effective_role: str, allowed_roles: Iterable[str]) -> None:
    allowed = set(allowed_roles)
    if effective_role not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{effective_role}' is not permitted for this operation (requires {sorted(allowed)})",
        )


async def resolve_project_role(
    db: AsyncSession,
    project_id: uuid.UUID,
    user: UserContext,
) -> tuple[Project, str]:
    """Ensure the project exists (not soft-deleted) and the user is a member (or admin)."""
    proj_res = await db.execute(
        select(Project).where(Project.project_id == project_id, Project.deleted_at.is_(None))
    )
    project = proj_res.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    mem_res = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.user_id,
        )
    )
    membership: Optional[ProjectMembership] = mem_res.scalar_one_or_none()
    if membership is not None:
        return project, membership.role
    if user.global_role == "admin":
        return project, "admin"
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied: user is not a member of this project",
    )
