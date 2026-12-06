"""Tests for database schema, scoped session context, and immutable audit_logs."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from dpr_auditai.db.models import AuditLog, Project, Structure, User
from dpr_auditai.db.session import create_engine_and_sessionmaker, get_scoped_db, init_schema
from dpr_auditai.security.auth import hash_password


@pytest.mark.asyncio
async def test_project_delete_preserves_audit_tombstone(tmp_path) -> None:
    db_path = tmp_path / "rls_audit.db"
    engine, maker = create_engine_and_sessionmaker(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    await init_schema(engine)

    user_id = uuid.uuid4()
    project_id = uuid.uuid4()
    async with get_scoped_db(maker) as db:
        db.add(User(
            user_id=user_id,
            email="officer@nhai.gov.in",
            full_name="Officer A",
            password_hash=hash_password("StrongPass123!"),
            global_role="reviewing_officer",
        ))
        await db.flush()
        db.add(Project(
            project_id=project_id,
            code="NH-753B",
            name="NH-753B Upgrade",
            project_type="HAM",
            lane_upgrade="2_TO_4_LANE",
            wrapped_dek=b"0" * 44,
            created_by=user_id,
        ))
        await db.flush()
        db.add(Structure(
            project_id=project_id,
            canonical_key="NH-753B:DESIGN:VUP:121300:UNKNOWN",
            structure_type="VUP",
            chainage_m=121300,
            chainage_basis="design",
        ))
        db.add(AuditLog(
            project_id=project_id,
            actor_id=user_id,
            action="PROJECT_CREATED",
            resource_type="project",
            resource_id=str(project_id),
        ))

    # Attempt to UPDATE or DELETE audit_logs must raise DB trigger error
    with pytest.raises(Exception):
        async with get_scoped_db(maker, project_id=project_id, user_id=user_id) as db:
            await db.execute(text("UPDATE audit_logs SET action = 'TAMPERED'"))

    with pytest.raises(Exception):
        async with get_scoped_db(maker, project_id=project_id, user_id=user_id) as db:
            await db.execute(text("DELETE FROM audit_logs"))

    # Deleting project cascades structures but leaves audit_logs + tombstone intact
    async with get_scoped_db(maker, project_id=project_id, user_id=user_id) as db:
        assert db.info["scoped_project_id"] == str(project_id)
        proj = (await db.execute(select(Project).where(Project.project_id == project_id))).scalar_one()
        await db.delete(proj)
        db.add(AuditLog(
            project_id=project_id,
            actor_id=user_id,
            action="PROJECT_DELETED_TOMBSTONE",
            resource_type="project",
            resource_id=str(project_id),
        ))

    async with get_scoped_db(maker) as db:
        logs = (await db.execute(select(AuditLog).where(AuditLog.project_id == project_id))).scalars().all()
        actions = {l.action for l in logs}
        assert actions == {"PROJECT_CREATED", "PROJECT_DELETED_TOMBSTONE"}
        structs = (await db.execute(select(Structure).where(Structure.project_id == project_id))).scalars().all()
        assert structs == []

    await engine.dispose()
