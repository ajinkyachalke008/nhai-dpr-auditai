"""Pydantic v2 domain and API contracts aligned with SPEC.md."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


VerificationMode = Literal[
    "numeric_match",
    "absence_check",
    "citation_check",
    "cross_doc_comparison",
]

RuleStatusLiteral = Literal["PASS", "FAIL", "NOT VERIFIABLE", "NOT RUN"]

CompletenessStateLiteral = Literal[
    "Missing",
    "Uploaded but not processed",
    "Found and successfully processed",
    "Present but not verified",
    "Unreadable",
    "Processing failed",
]

FindingStatusLiteral = Literal[
    "Potential discrepancy",
    "Evidence verified",
    "Needs manual verification",
    "Not verifiable",
    "Accepted",
    "Rejected",
    "superseded",
    "resolved_by_revision",
]


class SevenPointEvidence(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: uuid.UUID
    document_name: str
    page: Optional[int] = Field(None, ge=1)
    sheet_name: Optional[str] = None
    row: Optional[int] = Field(None, ge=0)
    col: Optional[str] = None
    value: Any
    table_or_element_ref: str
    unit: str
    comparison_pair: dict[str, Any]
    tolerance: dict[str, Any]
    verification_mode: VerificationMode
    bbox: Optional[tuple[float, float, float, float]] = None
    quote: str = Field(..., max_length=300)
    verified: bool = False
    verification_failure_reason: Optional[str] = None
    ocr_confidence: Optional[float] = None


class RuleMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_id: str
    legacy_rule_id: Optional[str] = None
    engine: Literal["A", "B", "C"]
    title: str
    irc_morth_document: str
    exact_clause: str
    edition: str
    applicability_conditions: dict[str, Any] = Field(default_factory=dict)
    unit: str
    threshold: dict[str, Any] = Field(default_factory=dict)
    severity: Literal["Critical", "Major", "Minor", "Advisory"]
    expert_verification_status: Literal["draft", "verified", "deprecated"] = "verified"


class ProjectCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2)
    project_type: Literal["HAM", "EPC", "BOT"]
    lane_upgrade: Literal["2_TO_4_LANE", "4_TO_6_LANE", "GREENFIELD"]
    retention_days: int = Field(365, ge=30, le=3650)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    project_id: uuid.UUID
    code: str
    name: str
    project_type: str
    lane_upgrade: str
    design_start_m: Optional[int] = None
    design_end_m: Optional[int] = None
    retention_days: int
    created_at: datetime


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: uuid.UUID
    project_id: uuid.UUID
    doc_name: str
    doc_type: str
    revision_number: str
    revision_seq: int
    issue_date: Optional[date] = None
    status: str
    road_section: Optional[str] = None
    package_name: Optional[str] = None
    sha256: str
    mime_type: str
    byte_size: int
    page_count: Optional[int] = None
    is_authoritative: bool
    supersedes_document_id: Optional[uuid.UUID] = None
    created_at: datetime


class AuthorityOverrideRequest(BaseModel):
    status: Literal["draft", "submitted", "approved", "superseded"]
    is_authoritative: bool
    reason: str = Field(..., min_length=5)


class CompletenessCheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    check_id: uuid.UUID
    required_item_key: str
    display_name: str
    is_conditional: bool
    state: CompletenessStateLiteral
    matched_document_id: Optional[uuid.UUID] = None
    reason: str
    checked_at: datetime


class AuditRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: uuid.UUID
    project_id: uuid.UUID
    status: Literal["queued", "running", "completed", "failed"]
    progress_pct: int
    current_stage: str
    error_detail: Optional[str] = None
    metrics_json: dict[str, Any] = Field(default_factory=dict)
    started_at: datetime
    completed_at: Optional[datetime] = None


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    finding_id: uuid.UUID
    project_id: uuid.UUID
    audit_run_id: uuid.UUID
    rule_id: str
    engine: Literal["A", "B", "C"]
    severity: str
    title: str
    finding_text: str
    boq_classification: Optional[str] = None
    status: str
    fingerprint: str
    chainage_m: Optional[int] = None
    doc_type: Optional[str] = None
    evidence_json: list[dict[str, Any]]
    code_ref: Optional[str] = None
    suggested_action: Optional[str] = None
    machine_generated: bool
    prior_finding_id: Optional[uuid.UUID] = None
    created_at: datetime


class FindingTransitionRequest(BaseModel):
    to_status: Literal[
        "Needs manual verification",
        "Evidence verified",
        "Not verifiable",
        "Clarification requested",
        "Accepted",
        "Rejected",
    ]
    rationale: Optional[str] = None


class FindingUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=300)
    finding_text: Optional[str] = Field(default=None, min_length=5, max_length=4000)
    severity: Optional[Literal["Critical", "Major", "Minor", "Advisory"]] = None
    suggested_action: Optional[str] = Field(default=None, max_length=2000)
    rationale: str = Field(..., min_length=10, max_length=1000)


class DisambiguationResolveRequest(BaseModel):
    resolution: Literal["linked", "split", "ignored"]
    resolved_structure_id: Optional[uuid.UUID] = None
    officer_note: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict[str, Any]
