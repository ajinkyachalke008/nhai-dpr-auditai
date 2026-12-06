"""Tests for 7-Point Evidence Verifier across all 4 verification modes."""

from __future__ import annotations

import uuid

from dpr_auditai.core.nirikshak_bridge import ensure_nirikshak_on_path
from dpr_auditai.core.schemas import SevenPointEvidence
from dpr_auditai.verifier.seven_point import EvidenceVerifier

ensure_nirikshak_on_path()
from nirikshak.ingest.loader import Document, DocumentSet, Page  # noqa: E402


def _make_verifier() -> EvidenceVerifier:
    doc_a = Document(
        doc_id="sch-a",
        name="Schedule A.pdf",
        path="vault://sch-a",
        page_count=19,
        pages={
            1: Page(number=1, text="Schedule A Extent"),
            19: Page(number=19, text="Appendix A-IV Design Chainage Corresponding to Existing Chainage"),
        },
    )
    doc_d = Document(
        doc_id="sch-d",
        name="Schedule D.pdf",
        path="vault://sch-d",
        page_count=2,
        pages={1: Page(number=1, text="Clause 2(a): refer to IRC:SP:73-2018 as the manual.")},
    )
    ds = DocumentSet(root="vault://", docs=[doc_a, doc_d])
    return EvidenceVerifier(ds=ds, unreadable_doc_names={"Corrupt.pdf"})


def test_verifier_four_modes() -> None:
    v = _make_verifier()
    uid = uuid.uuid4()

    # 1. numeric_match with bbox -> Evidence verified
    ev_num = SevenPointEvidence(
        document_id=uid, document_name="Schedule A.pdf", page=1, value=21,
        table_or_element_ref="table 0 row 1", unit="count",
        comparison_pair={"observed": 21, "expected_or_counterpart": 20},
        tolerance={"abs_tol": 0, "rule_operator": "=="},
        verification_mode="numeric_match", bbox=(10.0, 20.0, 100.0, 40.0), quote="21 bridges",
    )
    st, _ = v.verify([ev_num])
    assert st == "Evidence verified"

    # 2. numeric_match missing bbox + low OCR -> Needs manual verification
    ev_nobbox = ev_num.model_copy(update={"bbox": None, "ocr_confidence": 0.62})
    st_m, _ = v.verify([ev_nobbox])
    assert st_m == "Needs manual verification"

    # 3. citation_check -> Evidence verified
    ev_cit = SevenPointEvidence(
        document_id=uid, document_name="Schedule D.pdf", page=1, value="IRC:SP:73-2018",
        table_or_element_ref="Clause 2(a)", unit="code",
        comparison_pair={"observed": "IRC:SP:73-2018", "expected_or_counterpart": "IRC:SP:84-2019"},
        tolerance={"rule_operator": "mismatch"},
        verification_mode="citation_check", quote="IRC:SP:73-2018",
    )
    st_c, _ = v.verify([ev_cit])
    assert st_c == "Evidence verified"

    # 4. absence_check -> Evidence verified without bbox
    ev_abs = SevenPointEvidence(
        document_id=uid, document_name="Schedule A.pdf", page=19, value="ABSENT",
        table_or_element_ref="Appendix A-IV", unit="presence",
        comparison_pair={"observed": 0, "expected_or_counterpart": ">= 1"},
        tolerance={"rule_operator": "absent"},
        verification_mode="absence_check", quote="Appendix A-IV",
    )
    st_a, _ = v.verify([ev_abs])
    assert st_a == "Evidence verified"

    # 5. cross_doc_comparison against unreadable doc -> Not verifiable
    ev_unr = ev_num.model_copy(update={"document_name": "Corrupt.pdf", "verification_mode": "cross_doc_comparison"})
    st_u, _ = v.verify([ev_unr])
    assert st_u == "Not verifiable"
