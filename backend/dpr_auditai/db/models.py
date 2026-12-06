"""SQLAlchemy 2 ORM models matching the PostgreSQL 16 DDL in SPEC.md."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON, TypeDecorator


class GUID(TypeDecorator):
    """Platform-independent UUID type (PostgreSQL UUID or SQLite CHAR(36))."""

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


JSONType = JSON().with_variant(JSONB(), "postgresql")
IPType = String(64).with_variant(INET(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    global_role: Mapped[str] = mapped_column(String(32), nullable=False, default="reviewer")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Project(Base):
    __tablename__ = "projects"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    project_type: Mapped[str] = mapped_column(String(32), nullable=False)
    lane_upgrade: Mapped[str] = mapped_column(String(32), nullable=False)
    design_start_m: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    design_end_m: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    wrapped_dek: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    created_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ProjectMembership(Base):
    __tablename__ = "project_memberships"

    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Document(Base):
    __tablename__ = "documents"

    document_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    doc_name: Mapped[str] = mapped_column(Text, nullable=False)
    doc_type: Mapped[str] = mapped_column(String(48), nullable=False)
    revision_number: Mapped[str] = mapped_column(String(32), nullable=False, default="R0")
    revision_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    issue_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="submitted")
    road_section: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    package_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_file_uri: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    byte_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_authoritative: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    supersedes_document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("documents.document_id"), nullable=True
    )
    page_refs: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class DocumentRevision(Base):
    __tablename__ = "document_revisions"

    revision_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    revision_number: Mapped[str] = mapped_column(String(32), nullable=False)
    revision_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    issue_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    authority_reason: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.user_id"), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class CompletenessCheck(Base):
    __tablename__ = "completeness_checks"

    check_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    audit_run_id: Mapped[uuid.UUID] = mapped_column(GUID(), nullable=False)
    required_item_key: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    is_conditional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    matched_document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("documents.document_id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Structure(Base):
    __tablename__ = "structures"
    __table_args__ = (UniqueConstraint("project_id", "canonical_key", name="uq_structures_project_key"),)

    structure_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    canonical_key: Mapped[str] = mapped_column(String(160), nullable=False)
    structure_type: Mapped[str] = mapped_column(String(48), nullable=False)
    chainage_m: Mapped[int] = mapped_column(Integer, nullable=False)
    start_chainage_m: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    end_chainage_m: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    chainage_basis: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    direction: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")
    engineering_details: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    boq_details: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    source_evidence: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)


class UncertainMatch(Base):
    __tablename__ = "uncertain_matches"

    match_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    source_record: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    candidate_structures: Mapped[list[Any]] = mapped_column(JSONType, nullable=False)
    uncertainty_reason: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    resolved_structure_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("structures.structure_id", ondelete="SET NULL"), nullable=True
    )
    resolved_by: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.user_id"), nullable=True)
    officer_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class RuleDefinition(Base):
    __tablename__ = "rule_definitions"
    __table_args__ = (CheckConstraint("engine IN ('A', 'B', 'C')", name="ck_rule_engine"),)

    rule_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    legacy_rule_id: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    engine: Mapped[str] = mapped_column(String(1), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    irc_morth_document: Mapped[str] = mapped_column(Text, nullable=False)
    exact_clause: Mapped[str] = mapped_column(Text, nullable=False)
    edition: Mapped[str] = mapped_column(String(32), nullable=False)
    applicability_conditions: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    threshold: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    expert_verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")


class AuditRun(Base):
    __tablename__ = "audit_runs"

    run_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    triggered_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.user_id"), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="queued")
    progress_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_stage: Mapped[str] = mapped_column(String(64), nullable=False, default="queued")
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (CheckConstraint("engine IN ('A', 'B', 'C')", name="ck_finding_engine"),)

    finding_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    audit_run_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("audit_runs.run_id", ondelete="CASCADE"), nullable=False
    )
    rule_id: Mapped[str] = mapped_column(String(64), ForeignKey("rule_definitions.rule_id"), nullable=False)
    engine: Mapped[str] = mapped_column(String(1), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    finding_text: Mapped[str] = mapped_column(Text, nullable=False)
    boq_classification: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Potential discrepancy")
    fingerprint: Mapped[str] = mapped_column(String(16), nullable=False)
    chainage_m: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    doc_type: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    evidence_json: Mapped[list[Any]] = mapped_column(JSONType, nullable=False, default=list)
    code_ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suggested_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    machine_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    prior_finding_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("findings.finding_id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class FindingTransition(Base):
    __tablename__ = "finding_transitions"

    transition_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("findings.finding_id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.user_id"), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    from_status: Mapped[str] = mapped_column(String(32), nullable=False)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AuditLog(Base):
    """Append-only audit log decoupled from ON DELETE CASCADE on projects."""

    __tablename__ = "audit_logs"

    event_id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), nullable=False)
    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(48), nullable=False)
    resource_id: Mapped[str] = mapped_column(Text, nullable=False)
    ip_addr: Mapped[Optional[str]] = mapped_column(IPType, nullable=True)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=func.now())
