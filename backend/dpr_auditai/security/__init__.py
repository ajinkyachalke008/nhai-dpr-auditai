"""Immutable audit logging helper + security module exports."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import AuditLog
from .auth import (
    VALID_ROLES,
    UserContext,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from .egress_guard import ExternalAIEgressError, assert_no_external_ai_egress
from .rbac import ROLE_RANK, require_role, resolve_project_role
from .vault import VaultService


async def record_audit_event(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    actor_id: Optional[uuid.UUID],
    action: str,
    resource_type: str,
    resource_id: str,
    details: Optional[dict[str, Any]] = None,
    ip_addr: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        project_id=project_id,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_addr=ip_addr,
        details_json=details or {},
    )
    db.add(entry)
    await db.flush()
    return entry


__all__ = [
    "ExternalAIEgressError",
    "ROLE_RANK",
    "UserContext",
    "VALID_ROLES",
    "VaultService",
    "assert_no_external_ai_egress",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "hash_password",
    "record_audit_event",
    "require_role",
    "resolve_project_role",
    "verify_password",
]
