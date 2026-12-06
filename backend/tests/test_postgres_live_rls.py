"""Live PostgreSQL 16 integration test for SET LOCAL RLS isolation and audit_logs triggers."""

from __future__ import annotations

import os
import socket
import uuid

import pytest
from sqlalchemy import select, text

from dpr_auditai.db.models import AuditLog, Project, Structure, User
from dpr_auditai.db.session import create_engine_and_sessionmaker, get_scoped_db, init_schema
from dpr_auditai.security.auth import hash_password

DEFAULT_PG_URL = os.environ.get(
    "DPR_AUDITAI_POSTGRES_TEST_URL",
    "postgresql+asyncpg://dpr_auditai:change_me_local_only@127.0.0.1:5433/dpr_auditai",
)


def _pg_reachable() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 5433), timeout=1.5):
            return True
    except OSError:
        return False


@pytest.mark.asyncio
async def test_live_postgres_rls_and_audit_trigger() -> None:
    if not _pg_reachable():
        pytest.skip("PostgreSQL 16 not reachable on 127.0.0.1:5433")

    engine, maker = create_engine_and_sessionmaker(DEFAULT_PG_URL)
    await init_schema(engine)

    uid = uuid.uuid4()
    pid_a = uuid.uuid4()
    pid_b = uuid.uuid4()
    code_a = f"PG-A-{pid_a.hex[:6]}"
    code_b = f"PG-B-{pid_b.hex[:6]}"

    async with get_scoped_db(maker) as db:
        db.add(User(
            user_id=uid,
            email=f"pg_{uid.hex[:8]}@nhai.gov.in",
            full_name="PG Officer",
            password_hash=hash_password("PgPass#2026"),
            global_role="reviewing_officer",
        ))
        await db.flush()
        db.add_all([
            Project(project_id=pid_a, code=code_a, name="Proj A", project_type="HAM", lane_upgrade="2_TO_4_LANE", wrapped_dek=b"0" * 44, created_by=uid),
            Project(project_id=pid_b, code=code_b, name="Proj B", project_type="EPC", lane_upgrade="4_TO_6_LANE", wrapped_dek=b"0" * 44, created_by=uid),
        ])
        await db.flush()
        db.add_all([
            Structure(project_id=pid_a, canonical_key=f"{code_a}:DESIGN:VUP:1000:LHS", structure_type="VUP", chainage_m=1000, chainage_basis="design"),
            Structure(project_id=pid_b, canonical_key=f"{code_b}:DESIGN:VUP:2000:RHS", structure_type="VUP", chainage_m=2000, chainage_basis="design"),
        ])
        db.add(AuditLog(project_id=pid_a, actor_id=uid, action="PROJECT_CREATED", resource_type="project", resource_id=str(pid_a)))

    # Query structures WITHOUT WHERE project_id filter — RLS SET LOCAL must isolate strictly to pid_a!
    async with get_scoped_db(maker, project_id=pid_a, user_id=uid) as db:
        rows = (await db.execute(select(Structure))).scalars().all()
        assert len(rows) == 1
        assert rows[0].project_id == pid_a

    async with get_scoped_db(maker, project_id=pid_b, user_id=uid) as db:
        rows = (await db.execute(select(Structure))).scalars().all()
        assert len(rows) == 1
        assert rows[0].project_id == pid_b

    # Verify PostgreSQL BEFORE UPDATE OR DELETE trigger blocks tampering on audit_logs
    with pytest.raises(Exception, match="audit_logs is append-only"):
        async with get_scoped_db(maker) as db:
            await db.execute(text("UPDATE audit_logs SET action = 'HACK' WHERE project_id = :pid"), {"pid": pid_a})

    with pytest.raises(Exception, match="audit_logs is append-only"):
        async with get_scoped_db(maker) as db:
            await db.execute(text("DELETE FROM audit_logs WHERE project_id = :pid"), {"pid": pid_a})

    # Cleanup test projects while verifying audit_logs row remains
    async with get_scoped_db(maker) as db:
        for pid in (pid_a, pid_b):
            p = (await db.execute(select(Project).where(Project.project_id == pid))).scalar_one()
            await db.delete(p)
        db.add(AuditLog(project_id=pid_a, actor_id=uid, action="PROJECT_DELETED_TOMBSTONE", resource_type="project", resource_id=str(pid_a)))

    async with get_scoped_db(maker) as db:
        logs = (await db.execute(select(AuditLog).where(AuditLog.project_id == pid_a))).scalars().all()
        assert {l.action for l in logs} == {"PROJECT_CREATED", "PROJECT_DELETED_TOMBSTONE"}

    await engine.dispose()
