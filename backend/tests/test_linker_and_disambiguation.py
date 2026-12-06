"""Tests for pre-link R008 ordering, basis-isolated canonical keys, and Disambiguation Queue."""

from __future__ import annotations

import uuid

import pytest

from dpr_auditai.db.models import Project, User
from dpr_auditai.db.session import create_engine_and_sessionmaker, get_scoped_db, init_schema
from dpr_auditai.linker.structure_linker import link_structures
from dpr_auditai.security import hash_password


@pytest.mark.asyncio
async def test_intra_doc_r008_before_linking_and_basis_isolated_key(tmp_path) -> None:
    db_path = tmp_path / "linker.db"
    engine, maker = create_engine_and_sessionmaker(f"sqlite+aiosqlite:///{db_path.as_posix()}")
    await init_schema(engine)

    uid = uuid.uuid4()
    pid = uuid.uuid4()
    async with get_scoped_db(maker) as db:
        db.add(User(user_id=uid, email="ro@nhai.gov.in", full_name="RO", password_hash=hash_password("Pass1234!"), global_role="reviewing_officer"))
        await db.flush()
        proj = Project(
            project_id=pid, code="NH-753B", name="NH-753B", project_type="HAM",
            lane_upgrade="2_TO_4_LANE", wrapped_dek=b"0" * 44, created_by=uid,
        )
        db.add(proj)
        await db.flush()

        raw = [
            {"structure_type": "VUP", "chainage_m": 121325, "chainage_basis": "design", "side": "LHS", "source": {"doc_name": "Schedule B", "page": 3, "row": 1}},
            {"structure_type": "VUP", "chainage_m": 121325, "chainage_basis": "design", "side": "LHS", "source": {"doc_name": "Schedule B", "page": 3, "row": 2}},
            {"structure_type": "VUP", "chainage_m": 121325, "chainage_basis": "existing", "side": "LHS", "source": {"doc_name": "Schedule A", "page": 4, "row": 1}},
            {"structure_type": "VUP", "chainage_m": 121360, "chainage_basis": "design", "side": "RHS", "source": {"doc_name": "Schedule B", "page": 3, "row": 3}},
        ]
        res = await link_structures(db, proj, raw, appendix_a4_populated=False)
        assert len(res.prelink_duplicates) == 1
        assert res.prelink_duplicates[0]["chainage_m"] == 121325
        keys = {s.canonical_key for s in res.structures}
        assert "NH-753B:DESIGN:VUP:121325:LHS" in keys
        assert "NH-753B:EXISTING:VUP:121325:LHS" in keys
        assert len(res.uncertain_matches) >= 1
        reasons = {m.uncertainty_reason for m in res.uncertain_matches}
        assert "missing_appendix_a4_cross_basis" in reasons or "side_conflict" in reasons

    await engine.dispose()
