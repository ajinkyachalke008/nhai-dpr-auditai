"""Engine A — Technical Schedules, Cross-Document Cost Drift & Contamination Checks."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.schemas import SevenPointEvidence
from ..core.spatial import fmt
from .rule_catalog import LEGACY_TO_CANONICAL

ensure_nirikshak_on_path()
from nirikshak.extract.bundle import BundleFacts  # noqa: E402
from nirikshak.rules.engine import run_audit  # noqa: E402

_ENGINE_A_LEGACY_IDS = {"R001", "R002", "R006", "R007", "R008", "R009", "R010", "R012", "R013", "R014", "R016", "R018"}


@dataclass
class CandidateFinding:
    rule_id: str
    engine: str
    severity: str
    title: str
    finding_text: str
    evidence: list[SevenPointEvidence]
    chainage_m: Optional[int] = None
    doc_type: Optional[str] = None
    boq_classification: Optional[str] = None
    code_ref: Optional[str] = None
    suggested_action: Optional[str] = None
    fingerprint: str = ""

    def __post_init__(self) -> None:
        if not self.fingerprint:
            payload = json.dumps(
                [self.rule_id, self.title, self.chainage_m, [e.quote for e in self.evidence]],
                sort_keys=True,
            )
            self.fingerprint = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _convert_nirikshak_evidence(ob_ev: Any, rule_id: str, values: dict[str, Any]) -> SevenPointEvidence:
    if rule_id in ("R001", "R002", "R016"):
        mode = "absence_check"
        unit = "presence"
        val: Any = "ABSENT"
    elif rule_id == "R012":
        mode = "citation_check"
        unit = "code"
        val = values.get("cited", ob_ev.quote or "IRC:SP:73-2018")
    else:
        mode = "cross_doc_comparison"
        unit = "m"
        val = values.get("actual") or values.get("stated") or values.get("min") or ob_ev.quote or "extracted"

    return SevenPointEvidence(
        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, ob_ev.doc_name or "doc"),
        document_name=ob_ev.doc_name,
        page=ob_ev.page,
        row=ob_ev.row,
        col=ob_ev.col,
        value=val,
        table_or_element_ref=ob_ev.table or ob_ev.section or f"page {ob_ev.page or 1}",
        unit=unit,
        comparison_pair={"observed": val, "expected_or_counterpart": values, "source_a": ob_ev.doc_name},
        tolerance={"rule_operator": "mismatch" if mode == "citation_check" else "=="},
        verification_mode=mode,  # type: ignore[arg-type]
        bbox=tuple(ob_ev.bbox) if ob_ev.bbox else None,
        quote=(ob_ev.quote or ob_ev.section or ob_ev.doc_name)[:300],
    )


def run_engine_a(
    facts: BundleFacts,
    *,
    prelink_duplicates: Optional[list[dict[str, Any]]] = None,
    boq_total_a: Optional[float] = None,
    boq_recap_doc_name: str = "Cost Estimate.xlsx",
    boq_recap_sheet: str = "RECAP (HAM)",
    report_cost_inr: Optional[float] = None,
    report_cost_ref: Optional[dict[str, Any]] = None,
    contamination_hits: Optional[list[dict[str, Any]]] = None,
) -> list[CandidateFinding]:
    """Run Engine A checks over Schedule facts, pre-link R008, Main Report cost, and contamination."""
    findings: list[CandidateFinding] = []
    audit = run_audit(facts)

    for ob in audit.observations:
        if ob.rule_id not in _ENGINE_A_LEGACY_IDS:
            continue
        # If prelink_duplicates was supplied explicitly, skip duplicate R008 emission from legacy run_audit
        if ob.rule_id == "R008" and prelink_duplicates is not None:
            continue
        canon_id = LEGACY_TO_CANONICAL.get(ob.rule_id, ob.rule_id)
        evs = [_convert_nirikshak_evidence(e, ob.rule_id, ob.values) for e in ob.evidence]
        findings.append(CandidateFinding(
            rule_id=canon_id,
            engine="A",
            severity=ob.severity,
            title=ob.title,
            finding_text=ob.finding,
            evidence=evs,
            chainage_m=ob.values.get("chainage") if isinstance(ob.values.get("chainage"), int) else None,
            code_ref=ob.code_ref,
            suggested_action=ob.suggested_action,
            fingerprint=ob.fingerprint(),
        ))

    # Pre-link R008 check on raw per-document structures (before canonical structure linking)
    if prelink_duplicates:
        for dup in prelink_duplicates:
            src1 = dup["first"].get("source") or {}
            src2 = dup["duplicate"].get("source") or {}
            ch = int(dup["chainage_m"])
            evs = [
                SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, src.get("doc_name", "Schedule")),
                    document_name=src.get("doc_name", "Schedule"),
                    page=src.get("page") or 1,
                    row=src.get("row"),
                    value=fmt(ch),
                    table_or_element_ref=src.get("table") or src.get("section") or "Inventory",
                    unit="m",
                    comparison_pair={"observed": fmt(ch), "expected_or_counterpart": "unique per chainage+side"},
                    tolerance={"rule_operator": "<="},
                    verification_mode="numeric_match",
                    bbox=tuple(src["bbox"]) if src.get("bbox") else None,
                    quote=(src.get("quote") or f"{dup['structure_type']} at {fmt(ch)}")[:300],
                )
                for src in (src1, src2)
            ]
            findings.append(CandidateFinding(
                rule_id="ENG-A-SCHED-003",
                engine="A",
                severity="Major",
                title="Two structures of the same type share a chainage",
                finding_text=f"{dup['structure_type']} ({dup['chainage_basis']}, {dup['side']}) appears twice at {fmt(ch)}.",
                evidence=evs,
                chainage_m=ch,
                suggested_action="Confirm whether these are distinct carriageway structures or a duplicated schedule row.",
            ))

    # ENG-A-XDOC-COST-001: Main Report cost summary vs Cost Estimate Recap (A)
    if report_cost_inr is not None and boq_total_a is not None and boq_total_a > 0:
        diff = abs(report_cost_inr - boq_total_a)
        if diff > max(10_000.0, 0.00005 * boq_total_a):
            ref = report_cost_ref or {}
            findings.append(CandidateFinding(
                rule_id="ENG-A-XDOC-COST-001",
                engine="A",
                severity="Major",
                title="Main Report project cost disagrees with Cost Estimate Recap",
                finding_text=(
                    f"Main Report states Rs {report_cost_inr:,.2f}, while {boq_recap_sheet} "
                    f"states (A) Rs {boq_total_a:,.2f} (drift of Rs {diff:,.2f})."
                ),
                evidence=[
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, ref.get("doc_name", "Main Report")),
                        document_name=ref.get("doc_name", "Main Report"),
                        page=ref.get("page") or 1,
                        row=None,
                        value=report_cost_inr,
                        table_or_element_ref="Main Report Cost Summary",
                        unit="INR",
                        comparison_pair={"observed": report_cost_inr, "expected_or_counterpart": boq_total_a, "source_a": ref.get("doc_name", "Main Report"), "source_b": boq_recap_doc_name},
                        tolerance={"rel_tol": 0.0001, "rule_operator": "=="},
                        verification_mode="cross_doc_comparison",
                        quote=(ref.get("quote") or f"Main Report Cost: {report_cost_inr:,.2f}")[:300],
                    ),
                    SevenPointEvidence(
                        document_id=uuid.uuid5(uuid.NAMESPACE_DNS, boq_recap_doc_name),
                        document_name=boq_recap_doc_name,
                        page=None,
                        sheet_name=boq_recap_sheet,
                        row=0,
                        value=boq_total_a,
                        table_or_element_ref=boq_recap_sheet,
                        unit="INR",
                        comparison_pair={"observed": boq_total_a, "expected_or_counterpart": report_cost_inr},
                        tolerance={"rel_tol": 0.0001, "rule_operator": "=="},
                        verification_mode="cross_doc_comparison",
                        quote=f"{boq_recap_sheet} (A) = {boq_total_a:,.2f}",
                    ),
                ],
                doc_type="main_report",
                code_ref="Main DPR Report vs Cost Estimate Recap",
                suggested_action="Reconcile Main Report cost table with the authoritative Cost Estimate recapitulation.",
            ))

    # ENG-A-CONTAM-001: Cross-document stale project / lane-upgrade contamination
    for hit in (contamination_hits or [])[:5]:
        src_name = hit["source"]
        is_xlsx = src_name.lower().endswith((".xlsx", ".xlsm"))
        findings.append(CandidateFinding(
            rule_id="ENG-A-CONTAM-001",
            engine="A",
            severity="Major",
            title=f"Stale project or lane-config contamination ('{hit['token']}')",
            finding_text=f"Found unexpected token '{hit['token']}' ({hit['reason']}) in {src_name}.",
            evidence=[
                SevenPointEvidence(
                    document_id=uuid.uuid5(uuid.NAMESPACE_DNS, src_name),
                    document_name=src_name,
                    page=None if is_xlsx else (hit.get("page") or 1),
                    sheet_name=src_name if is_xlsx else None,
                    row=0 if is_xlsx else None,
                    value=hit["token"],
                    table_or_element_ref=f"page {hit.get('page') or 1}" if not is_xlsx else src_name,
                    unit="presence",
                    comparison_pair={"observed": hit["token"], "expected_or_counterpart": "consistent project metadata"},
                    tolerance={"rule_operator": "absent"},
                    verification_mode="citation_check",
                    quote=f"Contamination token: {hit['token']} in {src_name}"[:300],
                )
            ],
            suggested_action="Remove copy-pasted references from prior projects or mismatched lane templates.",
        ))

    return findings
