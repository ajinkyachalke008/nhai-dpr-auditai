"""Initial DPR-AuditAI schema with RLS policies and immutable audit_logs trigger."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

from dpr_auditai.db.models import Base
from dpr_auditai.db.session import _POSTGRES_RLS_TABLES, _SQLITE_TRIGGERS

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "sqlite":
        for stmt in _SQLITE_TRIGGERS:
            bind.execute(sa.text(stmt))
    elif bind.dialect.name == "postgresql":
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
            bind.execute(sa.text(stmt))
        for tbl in _POSTGRES_RLS_TABLES:
            bind.execute(sa.text(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;"))
            bind.execute(sa.text(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;"))
            bind.execute(sa.text(f"""
                CREATE POLICY {tbl}_project_isolation ON {tbl}
                USING (
                    current_setting('app.current_project_id', true) IS NULL
                    OR current_setting('app.current_project_id', true) = ''
                    OR project_id::text = current_setting('app.current_project_id', true)
                );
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
            bind.execute(sa.text(stmt))


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
