"""FastAPI application factory for DPR-AuditAI (/api/v1)."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from ..config import Settings, get_settings
from ..db.models import User
from ..db.session import create_engine_and_sessionmaker, get_scoped_db, init_schema
from ..engines.rule_catalog import seed_rule_definitions
from ..security import assert_no_external_ai_egress, hash_password
from .routes import audits, auth, disambiguation, documents, evaluation, exports, findings, projects


async def _ensure_default_users(maker) -> None:
    defaults = [
        ("officer@nhai.gov.in", "NHAI Reviewing Officer", "NhaiOfficer#2026", "reviewing_officer"),
        ("reviewer@nhai.gov.in", "DPR Technical Reviewer", "NhaiReviewer#2026", "reviewer"),
        ("admin@nhai.gov.in", "Platform Admin", "NhaiAdmin#2026", "admin"),
    ]
    async with get_scoped_db(maker) as db:
        await seed_rule_definitions(db)
        existing_emails = set(
            (await db.execute(select(User.email).where(User.email.in_([d[0] for d in defaults])))).scalars().all()
        )
        missing = [
            User(
                user_id=uuid.uuid4(),
                email=email,
                full_name=full_name,
                password_hash=hash_password(password),
                global_role=role,
            )
            for email, full_name, password, role in defaults
            if email not in existing_emails
        ]
        if missing:
            db.add_all(missing)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    cfg = settings or get_settings()
    assert_no_external_ai_egress(cfg)
    engine, maker = create_engine_and_sessionmaker(cfg.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await init_schema(engine)
        await _ensure_default_users(maker)
        yield
        await engine.dispose()

    app = FastAPI(title="DPR-AuditAI API", version="0.2.0", lifespan=lifespan)
    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_maker = maker

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Range", "Accept-Ranges", "Content-Disposition"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "product": "DPR-AuditAI"}

    prefix = "/api/v1"
    for mod in (auth, projects, documents, audits, disambiguation, findings, exports, evaluation):
        app.include_router(mod.router, prefix=prefix)

    return app


app = create_app()
