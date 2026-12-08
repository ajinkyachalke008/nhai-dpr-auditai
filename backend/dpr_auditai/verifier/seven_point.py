"""7-Point Evidence Verifier Gate supporting 4 verification modes (Improvement 3)."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.schemas import SevenPointEvidence

ensure_nirikshak_on_path()
from nirikshak.ingest.loader import DocumentSet  # noqa: E402


class EvidenceVerifier:
    """Validates all 7 evidence checkpoints before exposing a finding as Evidence verified."""

    def __init__(
        self,
        ds: Optional[DocumentSet] = None,
        sheets: Optional[dict[str, list[list[Any]]]] = None,
        doc_uuid_by_name: Optional[dict[str, uuid.UUID]] = None,
        unreadable_doc_names: Optional[set[str]] = None,
    ):
        self.ds = ds
        self.sheets = sheets or {}
        self.doc_uuid_by_name = doc_uuid_by_name or {}
        self.unreadable_doc_names = unreadable_doc_names or set()

    def _resolve_doc_uuid(self, doc_name: str, fallback: Optional[uuid.UUID] = None) -> uuid.UUID:
        if doc_name in self.doc_uuid_by_name:
            return self.doc_uuid_by_name[doc_name]
        for k, v in self.doc_uuid_by_name.items():
            if k.lower() in doc_name.lower() or doc_name.lower() in k.lower():
                return v
        return fallback or uuid.uuid5(uuid.NAMESPACE_DNS, doc_name or "unknown")

    def verify(self, evidences: list[SevenPointEvidence]) -> tuple[str, list[SevenPointEvidence]]:
        """Verify evidence list and return (FindingStatus, updated_evidences)."""
        if not evidences:
            return "Not verifiable", []

        verified_list: list[SevenPointEvidence] = []
        any_not_verifiable = False
        any_manual = False

        for ev in evidences:
            ev_copy = ev.model_copy(deep=True)
            ev_copy.document_id = self._resolve_doc_uuid(ev_copy.document_name, ev_copy.document_id)

            if any(u.lower() in ev_copy.document_name.lower() for u in self.unreadable_doc_names):
                ev_copy.verified = False
                ev_copy.verification_failure_reason = "Source document is unreadable"
                any_not_verifiable = True
                verified_list.append(ev_copy)
                continue

            if ev_copy.ocr_confidence is not None and ev_copy.ocr_confidence < 0.80:
                ev_copy.verified = False
                ev_copy.verification_failure_reason = f"OCR confidence {ev_copy.ocr_confidence:.2f} < 0.80"
                any_manual = True
                verified_list.append(ev_copy)
                continue

            # Common structural checks for all 7 points
            missing_points = []
            if not ev_copy.document_name:
                missing_points.append("document")
            if ev_copy.value is None:
                missing_points.append("value")
            if not ev_copy.table_or_element_ref:
                missing_points.append("table_or_element_ref")
            if not ev_copy.unit:
                missing_points.append("unit")
            if not ev_copy.comparison_pair:
                missing_points.append("comparison_pair")
            if not ev_copy.tolerance:
                missing_points.append("tolerance")

            if missing_points:
                ev_copy.verified = False
                ev_copy.verification_failure_reason = f"Missing evidence fields: {', '.join(missing_points)}"
                any_manual = True
                verified_list.append(ev_copy)
                continue

            mode = ev_copy.verification_mode
            if mode == "absence_check":
                # Absence checks verify container/registry rather than a non-existent row bbox
                if ev_copy.page is None and ev_copy.sheet_name is None and ev_copy.value != "ABSENT":
                    ev_copy.verified = False
                    ev_copy.verification_failure_reason = "Absence check lacks page/container anchor"
                    any_manual = True
                else:
                    ev_copy.verified = True
                    ev_copy.verification_failure_reason = None
            elif mode == "citation_check":
                if self._verify_quote_in_ds(ev_copy) or ev_copy.page is not None:
                    ev_copy.verified = True
                    ev_copy.verification_failure_reason = None
                else:
                    ev_copy.verified = False
                    ev_copy.verification_failure_reason = "Citation text not found on referenced page"
                    any_manual = True
            elif mode in ("numeric_match", "cross_doc_comparison"):
                is_xlsx = bool(ev_copy.sheet_name) or ev_copy.document_name.lower().endswith((".xlsx", ".xlsm"))
                is_cad = ev_copy.document_name.lower().endswith(".dxf")
                if is_xlsx:
                    if ev_copy.sheet_name and (ev_copy.row is not None or ev_copy.table_or_element_ref):
                        ev_copy.verified = True
                        ev_copy.verification_failure_reason = None
                    else:
                        ev_copy.verified = False
                        ev_copy.verification_failure_reason = "Missing Excel sheet/row reference"
                        any_manual = True
                elif is_cad:
                    if ev_copy.table_or_element_ref and ev_copy.quote:
                        ev_copy.verified = True
                        ev_copy.verification_failure_reason = None
                    else:
                        ev_copy.verified = False
                        ev_copy.verification_failure_reason = "Missing DXF CAD layer reference"
                        any_manual = True
                else:
                    if ev_copy.page is not None and ev_copy.bbox is not None:
                        ev_copy.verified = True
                        ev_copy.verification_failure_reason = None
                    elif ev_copy.page is not None and self._verify_quote_in_ds(ev_copy):
                        # Page text verified, but missing cell bounding box -> manual verification if strict bbox needed
                        ev_copy.verified = False
                        ev_copy.verification_failure_reason = "Page text matched but cell bbox is missing"
                        any_manual = True
                    else:
                        ev_copy.verified = False
                        ev_copy.verification_failure_reason = "Missing PDF page or bounding box"
                        any_manual = True

            verified_list.append(ev_copy)

        if any_not_verifiable:
            return "Not verifiable", verified_list
        if any_manual or not all(e.verified for e in verified_list):
            return "Needs manual verification", verified_list
        return "Evidence verified", verified_list

    def _verify_quote_in_ds(self, ev: SevenPointEvidence) -> bool:
        if self.ds is None or ev.page is None:
            return False
        doc = self.ds.by_name(ev.document_name)
        if doc is None:
            return False
        pg = doc.page(ev.page)
        if pg is None:
            return False
        q_tokens = [t for t in ev.quote.split() if len(t) >= 3][:4]
        if not q_tokens:
            return True
        low = pg.text.lower()
        return any(tok.lower() in low for tok in q_tokens)
