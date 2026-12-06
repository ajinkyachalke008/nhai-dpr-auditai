"""Async SQLAlchemy session management with PostgreSQL SET LOCAL RLS scoping."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from ..config import get_settings
from .models import Base


_SQLITE_TRIGGERS = [
    """
    CREATE TRIGGER IF NOT EXISTS audit_logs_no_update
    BEFORE UPDATE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'audit_logs is append-only: UPDATE forbidden');
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS audit_logs_no_delete
    BEFORE DELETE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'audit_logs is append-only: DELETE forbidden');
    END;
    """,
]

_POSTGRES_RLS_TABLES = (
    "documents",
    "document_revisions",
    "completeness_checks",
    "structures",
    "uncertain_matches",
    "audit_runs",
    "findings",
    "finding_transitions",
)


def create_engine_and_sessionmaker(database_url: Optional[str] = None) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    url = database_url or get_settings().database_url
    kwargs: dict = {"echo": False, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    engine = create_async_engine(url, **kwargs)
    if url.startswith("sqlite"):
        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _conn_record):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON;")
            cur.close()
    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    return engine, session_maker


async def init_schema(engine: AsyncEngine) -> None:
    """Create tables and immutability triggers (for dev/test SQLite or fresh Postgres)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if engine.dialect.name == "sqlite":
            for stmt in _SQLITE_TRIGGERS:
                await conn.execute(text(stmt))
        elif engine.dialect.name == "postgresql":
            for stmt in (
                """
                CREATE OR REPLACE FUNCTION forbid_audit_log_mutation() RETURNS trigger AS $$
                BEGIN
                    RAISE EXCEPTION 'audit_logs is append-only: % forbidden', TG_OP;
                END;
                $$ LANGUAGE plpgsql
                """,
                "DROP TRIGGER IF EXISTS audit_logs_immutable ON audit_logs",
                """
                CREATE TRIGGER audit_logs_immutable
                BEFORE UPDATE OR DELETE ON audit_logs
                FOR EACH ROW EXECUTE FUNCTION forbid_audit_log_mutation()
                """,
            ):
                await conn.execute(text(stmt))
            for tbl in _POSTGRES_RLS_TABLES:
                await conn.execute(text(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;"))
                await conn.execute(text(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;"))
                await conn.execute(text(f"""
                    DO $$ BEGIN
                        IF NOT EXISTS (
                            SELECT 1 FROM pg_policies WHERE tablename = '{tbl}' AND policyname = '{tbl}_project_isolation'
                        ) THEN
                            CREATE POLICY {tbl}_project_isolation ON {tbl}
                            USING (
                                current_setting('app.current_project_id', true) IS NULL
                                OR current_setting('app.current_project_id', true) = ''
                                OR project_id::text = current_setting('app.current_project_id', true)
                            );
                        END IF;
                    END $$;
                """))
            for stmt in (
                """
                DO $$ BEGIN
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'dpr_app_user') THEN
                        CREATE ROLE dpr_app_user NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
                    END IF;
                END $$;
                """,
                "GRANT USAGE ON SCHEMA public TO dpr_app_user",
                "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO dpr_app_user",
                "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO dpr_app_user",
            ):
                await conn.execute(text(stmt))


@asynccontextmanager
async def get_scoped_db(
    session_maker: async_sessionmaker[AsyncSession],
    project_id: Optional[uuid.UUID] = None,
    user_id: Optional[uuid.UUID] = None,
) -> AsyncGenerator[AsyncSession, None]:
    """Open an explicit transaction with PostgreSQL SET LOCAL RLS context."""
    async with session_maker() as session:
        async with session.begin():
            session.info["scoped_project_id"] = str(project_id) if project_id else None
            session.info["scoped_user_id"] = str(user_id) if user_id else None
            bind = session.get_bind()
            if bind is not None and bind.dialect.name == "postgresql":
                pid_val = str(project_id) if project_id else ""
                uid_val = str(user_id) if user_id else ""
                await session.execute(text("SELECT set_config('app.current_project_id', :pid, true)"), {"pid": pid_val})
                await session.execute(text("SELECT set_config('app.current_user_id', :uid, true)"), {"uid": uid_val})
                await session.execute(text("SET LOCAL ROLE dpr_app_user"))
            yield session
