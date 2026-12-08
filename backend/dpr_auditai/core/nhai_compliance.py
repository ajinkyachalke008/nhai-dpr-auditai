"""Evidence-based NHAI Innovation Hackathon 8.0 Problem Statement Compliance Audit Ledger."""

from __future__ import annotations

import json
from typing import Any, Literal

CompliancePrimaryStatus = Literal["YES", "NO"]
ComplianceDisplayStatus = Literal[
    "YES — IMPLEMENTED AND VERIFIED",
    "NO — PARTIALLY IMPLEMENTED",
    "NO — NOT VERIFIED",
]

AUDIT_VERIFICATION_DATE = "2026-12-08"


def _build_requirements() -> list[dict[str, Any]]:
    return [
        {
            "id": "REQ-1",
            "title": "Automated Information Extraction",
            "official_requirement": (
                "Automated extraction of information from DPR reports, technical schedules, "
                "tables, drawings, General Arrangement Drawings (GADs), BOQs and cost estimates."
            ),
            "primary_status": "NO",
            "display_status": "NO — PARTIALLY IMPLEMENTED",
            "implementation_description": (
                "Deterministic multi-format ingestion via IntelRouter and specialized extractors parses "
                "native/OCR PDFs (PyMuPDF + pdfplumber + PaddleOCR), bounded Excel workbooks (openpyxl), "
                "KMZ alignments, PPTX slide decks, and conditional DXF CAD files (ezdxf), retaining "
                "document/page/sheet/row/bbox provenance and normalizing chainages and units into metres."
            ),
            "sub_requirements": [
                {
                    "name": "1. DPR report text extraction",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "PyMuPDF extracts text/blocks and PaddleOCR handles scanned pages; "
                        "extract_report_cost_and_contamination() parses Main Report cost figures and stale "
                        "corridor/lane tokens, and extract_traffic_and_pavement_facts() extracts length_km, "
                        "design_speed_kmh, lane_upgrade, design_msa, and subgrade_cbr_pct from Traffic and "
                        "Pavement PDFs. Narrative crust/soil/ADT tables across all report sections are not "
                        "extracted, and docling is installed but not wired into IntelRouter."
                    ),
                },
                {
                    "name": "2. Technical schedule extraction",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "extract_schedule_bundle_facts() and nirikshak.extract.bundle.build_facts() extract "
                        "Schedule-A (extents, summary counts, culverts, bridges, Appendix A-IV), Schedule-B "
                        "(clearance specs, VUP/LVUP/SVUP/PUP/FLYOVER tables, road tables, sharp curves, bypasses), "
                        "Schedule-D (IRC citations), and TCS Schedule (.xlsx). Schedule-C (Project Facilities) "
                        "content is not extracted."
                    ),
                },
                {
                    "name": "3. Table and structured data extraction",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "extract_pdf_document() extracts PDF tables via PyMuPDF find_tables() with pdfplumber "
                        "fallback (for schedule/tcs/report PDFs <= 50 MB); read_xlsx_bounded() parses Excel "
                        "sheets with blank-row cutoff and formula error detection (#REF!, #DIV/0!, #VALUE!, #N/A)."
                    ),
                },
                {
                    "name": "4. Engineering drawing information extraction",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "extract_dxf_conditional() parses layers, vector paths, chainage callouts, and structure "
                        "pins from .dxf CAD files; extract_kmz_coordinates() parses KMZ tracks/markers; and "
                        "extract_pdf_drawing_callouts() extracts lightweight text-block structure/chainage "
                        "callouts from vector PDF drawings (with manual-review fallback for large/raster scans). "
                        "Raster orthoimagery drawings and CAD geometry/dimensions inside PDFs remain unparsed."
                    ),
                },
                {
                    "name": "5. GAD information extraction",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "Files matching 'gad' or 'furniture' are scanned by extract_pdf_drawing_callouts() for "
                        "text-block structure/chainage labels when vector text exists, but no extractor parses "
                        "GAD span arrangements, skew angles, clearances, pier/abutment dimensions, or title "
                        "blocks from PDF GADs (and DXF DIMENSION entities are not parsed)."
                    ),
                },
                {
                    "name": "6. BOQ extraction",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "extract_boq_payload() extracts Abstract/Measurement/BOQ sheets (desc, unit, qty, rate, "
                        "amount) and detects paired duplicate sheets."
                    ),
                },
                {
                    "name": "7. Cost estimate extraction",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "extract_boq_payload() and extract_cost() parse HAM/EPC Recap sheets for sub-estimates, "
                        "Total Civil Cost, Labour Cess, Utility Shifting, Total (A), and GST; "
                        "extract_alignment_curves() parses HCR Data, VCR, and K Values."
                    ),
                },
                {
                    "name": "8. Source document and page reference retention",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "SourceRef and SevenPointEvidence retain document_id, document_name, page, sheet_name, "
                        "row, col, table_or_element_ref, bbox, and quote."
                    ),
                },
                {
                    "name": "9. Unit and chainage normalisation",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "parse_chainage(), parse_range(), normalise_side(), normalise_direction(), "
                        "make_canonical_key(), and numeric_with_unit() normalise +, /, decimal km, and units."
                    ),
                },
            ],
            "supported_formats": [".pdf", ".xlsx", ".xlsm", ".pptx", ".kmz", ".dxf", ".zip"],
            "unsupported_formats": [".dwg", ".docx", ".doc", ".xls", ".csv", ".png", ".jpg", ".tiff"],
            "source_references": [
                "backend/dpr_auditai/intel/router.py (IntelRouter, extract_pdf_document, read_xlsx_bounded, extract_dxf_conditional)",
                "backend/dpr_auditai/registry/document_registry.py (_ALLOWED_EXTS, classify_doc_type, _expand_uploads)",
                "backend/dpr_auditai/extractors/schedules.py (extract_schedule_bundle_facts)",
                "backend/dpr_auditai/extractors/boq.py (extract_boq_payload)",
                "backend/dpr_auditai/extractors/alignment.py (extract_alignment_curves)",
                "backend/dpr_auditai/extractors/reports.py (extract_report_cost_and_contamination, extract_traffic_and_pavement_facts, extract_pdf_drawing_callouts)",
                "backend/dpr_auditai/extractors/auxiliary.py (extract_kmz_coordinates, extract_pptx_text)",
                "backend/dpr_auditai/core/spatial.py (parse_chainage, normalise_side, make_canonical_key)",
                "nirikshak/nirikshak/extract/bundle.py (build_facts)",
                "nirikshak/nirikshak/extract/tables.py (classify, structure_rows, range_rows, span_arrangement)",
            ],
            "test_evidence": [
                "backend/tests/test_intel_router_and_extractors.py (5/5 passed: OCR trigger, bounded XLSX + formula error, conditional ezdxf, docling/paddleocr import, wide BOQ recap)",
                "backend/tests/test_spatial_chainage.py (2/2 passed: chainage decimal suffix, side/direction/basis-isolated canonical keys)",
                "backend/tests/test_corridor_and_export_seal.py::test_kmz_haversine_tracks_and_markers (passed)",
                "backend/tests/test_priority4_xdoc_validation.py (PDF drawing callouts & Traffic/Pavement chapter extraction)",
            ],
            "last_verification_date": AUDIT_VERIFICATION_DATE,
            "known_limitations": [
                "PDF table extraction runs only when filename contains 'schedule', 'tcs', or 'report' and file size <= 50 MB (router.py:128).",
                "PDF files > 50 MB scan only the first 15 pages (router.py:129).",
                "Docling is declared in optional dependencies and imported in tests, but never invoked by IntelRouter.",
                "Schedule/table classifiers are regex-tuned to NH-753B Schedule-A/B header conventions.",
            ],
            "missing_functionality": [
                "Extraction of full PDF GAD geometry (span arrangements, clearances, piers, dimensions, title blocks) and raster/orthoimagery drawing sheets.",
                "Content extraction from Schedule-C (Project Facilities) and detailed Traffic/Pavement crust tables.",
                "Support for native .dwg, .docx/.doc, .xls, and .csv DPR artifacts.",
            ],
        },
        {
            "id": "REQ-2",
            "title": "Technical Validation",
            "official_requirement": (
                "Verification of design parameters, including geometric design parameters, against applicable "
                "IRC Codes, MoRTH requirements and other relevant technical provisions."
            ),
            "primary_status": "NO",
            "display_status": "NO — PARTIALLY IMPLEMENTED",
            "implementation_description": (
                "A deterministic 27-rule catalog (RULE_CATALOG) runs across Engine A (17 rules), Engine B "
                "(7 BOQ/cost rules), and Engine C (3 IRC:SP:84-2019 / IRC:SP:23-1983 geometric rules: "
                "IRC-SP84-HC-001, IRC-SP84-VC-001, IRC-SP84-SC-001), persisted in rule_definitions, "
                "executed by execute_audit_pipeline(), and tracked explicitly as PASS / FAIL / NOT VERIFIABLE / NOT RUN."
            ),
            "sub_requirements": [
                {
                    "name": "1. Technical validation engine & structured rule library",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "27 structured RuleMetadata definitions in rule_catalog.py seeded into rule_definitions "
                        "and executed deterministically by Engines A, B, and C without LLM chatbots."
                    ),
                },
                {
                    "name": "2. IRC & MoRTH authoritative thresholds and clause references",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "Engine C geometric rules enforce embedded authoritative IRC:SP:84-2019 (Cl. 2.2 Table 2.1 "
                        "design speed, Cl. 2.9.4 Table 2.6 min radius, Cl. 2.9.5 Table 2.7 SSD/ISD) and "
                        "IRC:SP:23-1983 parabolic K-value formulas independently of the DPR workbook's claimed "
                        "limits, with m/km and km/h unit validation. Engine A R012 checks IRC:SP:84-2019 vs "
                        "IRC:SP:73-2018 citations and R009 checks Cl. 2.10 clearances. However, Engine B still "
                        "cites generic MoRTH recap conventions rather than clause-level MoRTH 5th Rev specs."
                    ),
                },
                {
                    "name": "3. Applicability conditions",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "RuleMetadata.applicability_conditions is populated for Engine C geometric rules "
                        "(lane_upgrade, terrain, design_speed, sight_distance_criterion) and unit validation "
                        "rejects invalid/imperial tokens; Engine B checks project_type (HAM/EPC/BOT). "
                        "Pavement/bridge/cross-section rules and their applicability matrices remain absent."
                    ),
                },
                {
                    "name": "4. Calculations, non-compliant detection & 4-case testing",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "Verified count: 3 Engine C IRC geometric rules pass 4-case (pass/violate/boundary/"
                        "missing_input + unit/terrain) tests; 7 Engine B arithmetic/formula/unit rules and "
                        "17 Engine A consistency/xdoc/completeness rules run deterministically. Pavement (IRC:37/"
                        "IRC:58), bridge/culvert (IRC:6), superelevation, gradient, and MoRTH material specs are not implemented."
                    ),
                },
                {
                    "name": "5. Missing inputs marked as Not verifiable",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "Engines A, B, and C emit explicit per-rule status ('PASS', 'FAIL', 'NOT VERIFIABLE', "
                        "'NOT RUN') via metrics_json['rule_outcomes']; get_project_dashboard() never converts "
                        "skipped, unexecuted, or missing-input rules into PASS."
                    ),
                },
            ],
            "source_references": [
                "backend/dpr_auditai/engines/rule_catalog.py (RULE_CATALOG — 27 rules with applicability & tables)",
                "backend/dpr_auditai/engines/engine_c.py (run_engine_c: authoritative IRC:SP:84-2019 & IRC:SP:23 tables)",
                "backend/dpr_auditai/extractors/alignment.py (_parse_length_metres, _parse_speed_kmh)",
                "backend/dpr_auditai/engines/engine_b.py (run_engine_b: 7 BOQ/cost rules)",
                "backend/dpr_auditai/engines/engine_a.py (run_engine_a: 17 consistency/completeness/xdoc rules)",
                "backend/dpr_auditai/api/routes/projects.py (get_project_dashboard 4-state rule outcomes)",
            ],
            "test_evidence": [
                "backend/tests/rules/test_irc_rules_4case.py (4/4 passed: authoritative IRC:SP:84/23 limits, units, terrain, 4-case matrix)",
                "backend/tests/test_priority1_and_2_remediation.py (PASS/FAIL/NOT VERIFIABLE/NOT RUN dashboard regression)",
                "backend/tests/rules/test_engine_b.py (1/1 passed: HAM/EPC utility GST & 3-way classification)",
                "ground_truth/runner.py (TEST-004 curve radius violation F1=1.0)",
            ],
            "last_verification_date": AUDIT_VERIFICATION_DATE,
            "known_limitations": [
                "Verified technical code rule count: 3 Engine C authoritative IRC:SP:84-2019/IRC:SP:23 geometric rules + R012 citation + R009 clearance + 7 BOQ arithmetic/unit rules.",
                "Non-geometric technical domains (pavement crust IRC:37/58, bridge IRC:6 hydrology/loading, gradient, superelevation, MoRTH 5th Rev specs) remain unimplemented.",
            ],
            "missing_functionality": [
                "Pavement crust design (IRC:37/IRC:58), bridge structural/hydrological design (IRC:6), carriageway/shoulder width, superelevation, and gradient rules.",
                "Granular MoRTH 5th Revision specification clause checks.",
            ],
        },
        {
            "id": "REQ-3",
            "title": "Technical Schedule Validation",
            "official_requirement": (
                "Cross-check technical schedules against DPR reports, design chapters, drawings and other "
                "supporting documents to identify inconsistencies in chainages, structure details, dimensions "
                "and other parameters."
            ),
            "primary_status": "NO",
            "display_status": "NO — PARTIALLY IMPLEMENTED",
            "implementation_description": (
                "Engine A, structure_linker.py, and Engine B validate intra-schedule consistency (R006–R010, "
                "R013, R014, R017, R018), Main Report cost vs Cost Estimate Recap (ENG-A-XDOC-COST-001), "
                "cross-document contamination (ENG-A-CONTAM-001), Schedule-A vs Schedule-B reconciliation "
                "(ENG-A-XDOC-SCHED-001), Traffic/Pavement chapter checks (ENG-A-XDOC-CHAP-001), BOQ lengths "
                "& structure counts vs Schedules with dual evidence (ENG-B-UNIT-001), DXF + vector PDF "
                "drawing callouts vs Schedules (ENG-A-CAD-001), and ambiguous matching via DisambiguationQueue."
            ),
            "sub_requirements": [
                {
                    "name": "1. Schedule vs DPR report comparison",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "ENG-A-XDOC-COST-001 compares Main Report cost vs Cost Estimate Recap, and ENG-A-CONTAM-001 "
                        "checks stale project/lane tokens. Technical schedule details (structures, spans, widths, "
                        "clearances) are not cross-checked against Main DPR Report narrative chapters."
                    ),
                },
                {
                    "name": "2. Schedule vs design chapter comparison",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "ENG-A-XDOC-CHAP-001 cross-checks Traffic Survey and Pavement Design PDF project length "
                        "and lane configuration against Schedule design extent and project scope, emitting a "
                        "transparent Needs manual verification advisory when chapter tokens are absent. "
                        "Traffic MSA/CBR vs pavement crust thickness is not checked."
                    ),
                },
                {
                    "name": "3. Schedule vs drawing comparison",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "ENG-A-CAD-001 cross-checks .dxf CAD annotations and vector PDF drawing text callouts "
                        "against Schedule-A/B within +/-250 m, emitting Needs manual verification for large/raster "
                        "PDF drawings. Orthoimagery PDFs, GAD span geometry, and KMZ tracks are not compared."
                    ),
                },
                {
                    "name": "4. Chainage mismatch & ambiguous matching handling",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "R007 (outside extent), R008 (duplicate chainage), R013 (design vs existing km), "
                        "R018 (TCS coverage gaps), ENG-A-CAD-001 (+/-250 m), and link_structures() queuing "
                        "UncertainMatch (missing_appendix_a4_cross_basis, side_conflict, chainage_offset_10_to_150m)."
                    ),
                },
                {
                    "name": "5. Structure identification, type, dimension, span & quantity comparison",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "R006 checks Schedule-A summary vs inventory; R009 checks clearance; R010 checks flyover "
                        "span sum; ENG-A-XDOC-SCHED-001 reconciles Schedule-A vs Schedule-B crossing types when "
                        "Appendix A-IV is populated (transparent Needs manual verification when empty); and "
                        "ENG-B-UNIT-001 reconciles Service Road/Slip Road/Separator lengths and 9 structure types "
                        "(VUP/LVUP/SVUP/PUP/FLYOVER/Bridges/Culverts) in BOQ vs Schedules. Span/width mismatches "
                        "across separate documents and pavement layer BOQ quantities remain unimplemented."
                    ),
                },
                {
                    "name": "6. Source references for both conflicting values",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "ENG-A-XDOC-COST-001, ENG-A-CAD-001, ENG-A-XDOC-SCHED-001, ENG-B-UNIT-001, and R012 emit "
                        "dual source references across conflicting artifacts; however, R018 in nirikshak/rules/"
                        "engine.py:641 still hardcodes doc_name='Cost Estimate - Road works (R4).xlsx'."
                    ),
                },
            ],
            "source_references": [
                "backend/dpr_auditai/engines/engine_a.py (ENG-A-XDOC-COST-001, CONTAM-001, CAD-001, XDOC-SCHED-001, XDOC-CHAP-001)",
                "backend/dpr_auditai/engines/engine_b.py (ENG-B-UNIT-001 dual BOQ + Schedule evidence)",
                "backend/dpr_auditai/extractors/reports.py (extract_traffic_and_pavement_facts, extract_pdf_drawing_callouts)",
                "backend/dpr_auditai/linker/structure_linker.py (run_prelink_r008, link_structures)",
                "nirikshak/nirikshak/rules/engine.py (r006_counts..r010_span_math, r013_length, r014_pup_widths, r018_tcs_coverage)",
                "backend/dpr_auditai/api/routes/disambiguation.py (list_disambiguation, resolve_disambiguation)",
            ],
            "test_evidence": [
                "backend/tests/test_priority4_xdoc_validation.py (4/4 passed: Schedule A/B conflict & manual fallback, Traffic/Pavement chapters, vector/lazy PDF drawings, BOQ counts)",
                "backend/tests/rules/test_engine_a.py (1/1 passed: cost drift, contamination, pre-link R008)",
                "backend/tests/test_linker_and_disambiguation.py (1/1 passed: pre-link R008, basis-isolated canonical keys, uncertain matches)",
                "ground_truth/runner.py (TEST-002 Schedule A count & Schedule D manual mismatch, F1=1.0)",
            ],
            "last_verification_date": AUDIT_VERIFICATION_DATE,
            "known_limitations": [
                "When Appendix A-IV chainage correspondence is absent or drawings are raster/orthoimagery PDFs, cross-document checks transparently emit Needs manual verification rather than guessing matches.",
                "R018 hardcodes doc_name='Cost Estimate - Road works (R4).xlsx' in nirikshak/rules/engine.py:641.",
            ],
            "missing_functionality": [
                "Cross-checking PDF GAD span/pier dimensions against Schedule-B tables on raster/CAD drawings.",
                "Traffic MSA/CBR vs pavement crust thickness and full BOQ earthwork/pavement quantity derivation.",
            ],
        },
        {
            "id": "REQ-4",
            "title": "Completeness & Consistency Checks",
            "official_requirement": (
                "Identify missing information, discrepancies and inconsistencies across DPR documents, "
                "schedules, drawings and estimates."
            ),
            "primary_status": "NO",
            "display_status": "NO — PARTIALLY IMPLEMENTED",
            "implementation_description": (
                "evaluate_completeness() evaluates project-configurable templates (HAM/BOT/EPC/GREENFIELD) "
                "into 6 states ('Missing', 'Uploaded but not processed', 'Found and successfully processed', "
                "'Present but not verified', 'Unreadable', 'Processing failed') using authentic per-document "
                "extracted fact counts. Engine A/B rules detect empty Appendix A-IV (R001), missing Schedules "
                "A–D (R002), omitted clearance specs (R016), TCS gaps (R018), broken Excel formulas, and duplicate BOQ sheets."
            ),
            "sub_requirements": [
                {
                    "name": "1. Missing required document & supporting drawing detection",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "template_for_project() and evaluate_completeness() classify absent documents/drawings "
                        "as 'Missing'; R002 emits ENG-A-COMP-002 when Schedules A–D are absent."
                    ),
                },
                {
                    "name": "2. Missing schedule information & structure records",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "Detects empty Appendix A-IV (R001), missing underpass clearance spec (R016), uncovered "
                        "TCS segments (R018), Schedule-A vs Schedule-B gaps (ENG-A-XDOC-SCHED-001), and "
                        "intra-Schedule-A count mismatches (R006). Missing structure records on raster/PDF GADs "
                        "or unparsed Schedule-C chapters are not automatically detected."
                    ),
                },
                {
                    "name": "3. Unreadable & failed document handling (distinct from Missing)",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "_check_magic_and_pages(), extract_pdf_document(), IntelRouter per-doc error trapping, "
                        "and evaluate_completeness() classify corrupt/zero-page PDFs as 'Unreadable' and parser "
                        "exceptions as 'Processing failed'; EvidenceVerifier marks unreadable-backed findings 'Not verifiable'."
                    ),
                },
                {
                    "name": "4. Present-not-verified & Uploaded-not-processed status accuracy",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "Hardcoded fact_count=1 in worker.py was removed: each document computes true extracted "
                        "facts so readable PDFs with 0 extracted facts display 'Present but not verified' (with "
                        "not_verified_reason), while pre-audit uploads display 'Uploaded but not processed'."
                    ),
                },
                {
                    "name": "5. Cross-document, BOQ & chapter parameter consistency",
                    "status": "NO — PARTIALLY IMPLEMENTED",
                    "detail": (
                        "Detects Recap/BOQ arithmetic errors, duplicate sheets, road/structure BOQ unit/count "
                        "mismatches, Main Report cost drift, Schedule-D manual contradiction, chapter length/lane "
                        "mismatches, and stale tokens. Full Traffic MSA/CBR vs Pavement crust checks remain incomplete."
                    ),
                },
            ],
            "source_references": [
                "backend/dpr_auditai/registry/completeness.py (classify_document_completeness, evaluate_completeness)",
                "backend/dpr_auditai/registry/document_registry.py (_check_magic_and_pages, classify_doc_type)",
                "backend/dpr_auditai/api/worker.py (per-document fact_count & doc_processing_errors)",
                "backend/dpr_auditai/api/routes/projects.py (get_completeness pre-audit & delta handling)",
                "backend/dpr_auditai/verifier/seven_point.py (EvidenceVerifier unreadable -> Not verifiable)",
                "frontend/src/components/CompletenessMatrix.tsx",
            ],
            "test_evidence": [
                "backend/tests/test_priority1_and_2_remediation.py (all 6 completeness states tested with actual PDF/DOC artifacts)",
                "backend/tests/test_registry_precedence_completeness.py (ZipSlip, precedence, 6-state matrix)",
                "backend/tests/test_seven_point_verifier.py (unreadable document -> Not verifiable)",
                "frontend/src/components/__tests__/CompletenessMatrix.test.tsx (6-state filter & badge verification)",
            ],
            "last_verification_date": AUDIT_VERIFICATION_DATE,
            "known_limitations": [
                "Plan & Profile / GAD Drawings and KMZ remain marked is_conditional=True.",
                "Readable PDFs lacking text/structured tokens accurately fall back to 'Present but not verified' rather than fabricating extractions.",
            ],
            "missing_functionality": [
                "Schedule-C (Project Facilities) extraction and Traffic MSA/CBR vs Pavement crust consistency checks.",
            ],
        },
        {
            "id": "REQ-5",
            "title": "Automated Generation of Review Observations",
            "official_requirement": (
                "Generate structured observations identifying potential deficiencies, supporting evidence, "
                "source-document references and applicable technical requirements wherever relevant."
            ),
            "primary_status": "YES",
            "display_status": "YES — IMPLEMENTED AND VERIFIED",
            "implementation_description": (
                "Engines A, B, and C generate structured CandidateFinding records validated by the 7-Point "
                "EvidenceVerifier and persisted as Finding rows with deterministic fingerprints, "
                "SevenPointEvidence JSON payloads, severity tiers, suggested compliance actions, officer "
                "lifecycle statuses, and 5-format exports (DOCX, XLSX, PDF, JSON, Markdown) embedding "
                "cropped proof PNGs and SHA-256 sign-off seals."
            ),
            "sub_requirements": [
                {
                    "name": "1. Unique ID, category/rule ID, severity, title & technical explanation",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "Finding stores finding_id (UUID), fingerprint, rule_id, engine (A/B/C), boq_classification, "
                        "severity (Critical/Major/Minor/Advisory), title, and finding_text."
                    ),
                },
                {
                    "name": "2. Source document, page/sheet/table/bbox & extracted vs conflicting values",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "SevenPointEvidence records document_id, document_name, page, sheet_name, row, col, "
                        "table_or_element_ref, bbox, value, unit, comparison_pair, tolerance, quote, and code_ref."
                    ),
                },
                {
                    "name": "3. Suggested compliance action, verification status & officer review status",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "suggested_action, EvidenceVerifier status ('Evidence verified' / 'Needs manual verification' / "
                        "'Not verifiable'), and officer review transitions ('Accepted' / 'Rejected') with "
                        "FindingTransition history."
                    ),
                },
                {
                    "name": "4. Grounded in source documents & exportable review memoranda",
                    "status": "YES — IMPLEMENTED AND VERIFIED",
                    "detail": (
                        "Verified end-to-end across synthetic NH-753B bundle, TEST-001..TEST-005 ground-truth "
                        "cases, and DOCX/XLSX/PDF/JSON/MD exporters."
                    ),
                },
            ],
            "source_references": [
                "backend/dpr_auditai/db/models.py (Finding, FindingTransition)",
                "backend/dpr_auditai/core/schemas.py (SevenPointEvidence, FindingRead)",
                "backend/dpr_auditai/engines/engine_a.py (CandidateFinding)",
                "backend/dpr_auditai/verifier/seven_point.py (EvidenceVerifier)",
                "backend/dpr_auditai/export/exporter.py (export_bundle, compute_signoff_seal)",
                "backend/dpr_auditai/api/routes/findings.py (list_findings, patch_finding_status, render_evidence)",
            ],
            "test_evidence": [
                "backend/tests/test_api_end_to_end.py (1/1 passed: full upload -> audit -> findings -> transitions -> 5 exports)",
                "backend/tests/test_ground_truth_isolation.py (1/1 passed: TEST-001..TEST-005, precision=1.0, recall=1.0, F1=1.0)",
                "backend/tests/test_exporters.py (2/2 passed: 5 export formats & DOCX rule count)",
                "backend/tests/test_corridor_and_export_seal.py (3/3 passed: cropped PNG & SHA-256 seal flip)",
            ],
            "last_verification_date": AUDIT_VERIFICATION_DATE,
            "known_limitations": [
                "R018 in nirikshak/rules/engine.py:641 hardcodes doc_name='Cost Estimate - Road works (R4).xlsx' when triggered via Engine A.",
                "Observation category relies on engine ('A'|'B'|'C') and rule_id prefix rather than a dedicated NHAI domain category field.",
            ],
            "missing_functionality": [],
        },
    ]


def _build_characteristics() -> list[dict[str, Any]]:
    return [
        {
            "id": "CHAR-A",
            "title": "A. Evidence Traceability",
            "primary_status": "YES",
            "display_status": "YES — IMPLEMENTED AND VERIFIED",
            "summary": (
                "SevenPointEvidence links findings to document, page/sheet, row, table/element ref, extracted "
                "value, comparison pair, code_ref, and suggested_action. EvidenceInspectorPdfJs renders PDFs via "
                "PDF.js HTTP 206 streaming + yellow/red bbox overlays, XLSX workbooks with highlighted target rows, "
                "and DXF CAD drawings as vector SVGs with structure pins via /evidence/{eid}/inspect."
            ),
            "source_references": [
                "frontend/src/components/EvidenceInspectorPdfJs.tsx",
                "backend/dpr_auditai/api/routes/documents.py (stream_document_file HTTP 206)",
                "backend/dpr_auditai/api/routes/findings.py (render_evidence, inspect_evidence)",
                "backend/dpr_auditai/verifier/render.py (render_pdf_evidence_png)",
            ],
            "test_evidence": [
                "backend/tests/test_api_end_to_end.py (HTTP 206 byte-range check)",
                "backend/tests/test_corridor_and_export_seal.py (cropped PNG evidence rendering)",
                "backend/tests/test_priority5_workflow_and_inspect.py (XLSX row & DXF CAD vector inspect endpoints)",
                "frontend/src/components/__tests__/EvidenceInspectorPdfJs.test.tsx (XLSX row highlight & DXF SVG)",
            ],
            "known_limitations": [
                "Some nirikshak-wrapped rules (e.g., R018) emit SourceRef without cell-level bbox coordinates.",
            ],
            "missing_functionality": [],
        },
        {
            "id": "CHAR-B",
            "title": "B. Severity Classification",
            "primary_status": "YES",
            "display_status": "YES — IMPLEMENTED AND VERIFIED",
            "summary": (
                "All observations are deterministically classified into Critical, Major, Minor, and Advisory "
                "tiers governed by RuleDefinition / RULE_CATALOG and engine rule logic."
            ),
            "source_references": [
                "backend/dpr_auditai/core/schemas.py (RuleMetadata.severity)",
                "backend/dpr_auditai/engines/rule_catalog.py (RULE_CATALOG)",
                "nirikshak/nirikshak/rules/engine.py",
                "backend/dpr_auditai/api/routes/projects.py (severity_counts)",
            ],
            "test_evidence": [
                "backend/tests/rules/test_engine_a.py, test_engine_b.py, test_irc_rules_4case.py",
                "backend/tests/test_api_end_to_end.py",
            ],
            "known_limitations": [],
            "missing_functionality": [],
        },
        {
            "id": "CHAR-C",
            "title": "C. Source-Grounded Outputs",
            "primary_status": "YES",
            "display_status": "YES — IMPLEMENTED AND VERIFIED",
            "summary": (
                "Outputs are 100% deterministic with zero external AI egress (NO_EXTERNAL_AI=true), an optional "
                "number-validated local narrator (validate_narration_numbers), 7-Point EvidenceVerifier gate, "
                "authentic per-document completeness fact counts, and truthful 4-state dashboard rule reporting "
                "(PASS / FAIL / NOT VERIFIABLE / NOT RUN)."
            ),
            "source_references": [
                "backend/dpr_auditai/security/egress_guard.py",
                "backend/dpr_auditai/lifecycle/narrator.py (validate_narration_numbers)",
                "backend/dpr_auditai/verifier/seven_point.py (EvidenceVerifier)",
                "backend/dpr_auditai/api/routes/projects.py (get_project_dashboard 4-state outcomes)",
                "backend/dpr_auditai/api/worker.py (per-document fact_count & force_manual_verification)",
            ],
            "test_evidence": [
                "backend/tests/test_security_vault_rbac.py::test_egress_guard_blocks_external_ai",
                "backend/tests/test_finding_lifecycle_and_reaudit.py (narrator rejects fabricated numbers)",
                "backend/tests/test_priority1_and_2_remediation.py (4-state rule outcomes & 6-state completeness)",
                "backend/tests/test_seven_point_verifier.py",
            ],
            "known_limitations": [],
            "missing_functionality": [],
        },
        {
            "id": "CHAR-D",
            "title": "D. Human-in-the-Loop Review",
            "primary_status": "YES",
            "display_status": "YES — IMPLEMENTED AND VERIFIED",
            "summary": (
                "Officers can inspect PDF/XLSX/DXF evidence, Accept or Reject findings, transition to "
                "'Clarification requested' (>=10-char rationale required, keeps SHA-256 seal PROVISIONAL_DRAFT), "
                "edit observation wording via RBAC-protected PATCH /findings/{fid} preserving immutable evidence_json "
                "and logging OBSERVATION_EDITED, resolve DisambiguationQueue, override document authority, and "
                "seal exports with deterministic SHA-256 hashes."
            ),
            "source_references": [
                "backend/dpr_auditai/lifecycle/state_machine.py (transition_finding, edit_finding_observation)",
                "backend/dpr_auditai/api/routes/findings.py (patch_finding_status, patch_finding_observation)",
                "backend/dpr_auditai/lifecycle/reaudit.py (reconcile_reaudit_findings)",
                "backend/dpr_auditai/api/routes/disambiguation.py",
                "frontend/src/components/FindingStatusPanel.tsx",
                "frontend/src/components/DisambiguationQueue.tsx",
            ],
            "test_evidence": [
                "backend/tests/test_priority5_workflow_and_inspect.py (Clarification requested & wording edit RBAC)",
                "backend/tests/test_finding_lifecycle_and_reaudit.py",
                "backend/tests/test_api_end_to_end.py",
                "frontend/src/components/__tests__/FindingStatusPanel.test.tsx",
                "frontend/src/components/__tests__/DisambiguationQueue.test.tsx",
            ],
            "known_limitations": [],
            "missing_functionality": [],
        },
    ]


def _build_demo_requirements() -> list[dict[str, Any]]:
    return [
        {
            "id": "DEMO-1",
            "title": "Prototype Demonstration 1 — Technical Schedule Validation",
            "primary_status": "YES",
            "display_status": "YES — IMPLEMENTED AND VERIFIED",
            "summary": (
                "Real PDF/XLSX/DXF/KMZ/ZIP DPR bundles can be uploaded via NewDprWizard (or seeded via "
                "NH-753B sample bundle), decrypted from Vault, extracted, linked, and validated across "
                "Schedule-A, Schedule-B, Schedule-D, TCS Schedule, and Curve Reports with PDF bbox evidence."
            ),
            "verified_capabilities": [
                "Real file upload & encrypted Vault storage via POST /api/v1/projects/{pid}/documents/upload.",
                "Deterministic extraction of Schedule-A/B tables, TCS schedule, and Curve Reports.",
                "Detection of empty Appendix A-IV (R001), count mismatches (R006), out-of-extent structures (R007), duplicates (R008), clearance deficits (R009), span sums (R010), TCS gaps (R018), and curve limits.",
                "Tested on dynamic TEST-001..TEST-005 ground-truth bundles (F1=1.0) and E2E FastAPI workflow.",
            ],
            "limitations": [
                "Built-in NH-753B sample seeder uses a synthetically generated fixture (generate_sample_bundle.py); real PDF GADs and Schedule-C are not extracted.",
            ],
        },
        {
            "id": "DEMO-2",
            "title": "Prototype Demonstration 2 — Cross-Document Consistency Checking",
            "primary_status": "NO",
            "display_status": "NO — PARTIALLY IMPLEMENTED",
            "summary": (
                "Cross-document consistency is demonstrably working for Main Report cost vs Cost Estimate "
                "Recap (ENG-A-XDOC-COST-001), Schedule-D vs Schedule-B manual check (R012), Schedule-A vs "
                "Schedule-B reconciliation (ENG-A-XDOC-SCHED-001), Traffic/Pavement chapter checks "
                "(ENG-A-XDOC-CHAP-001), BOQ lengths & structure counts vs Schedules (ENG-B-UNIT-001), "
                "cross-doc contamination (ENG-A-CONTAM-001), and DXF / vector PDF drawing callouts vs Schedules "
                "(ENG-A-CAD-001), while emitting transparent manual-verification notices when scans lack tokens."
            ),
            "verified_capabilities": [
                "Main Report stated civil cost vs Excel RECAP (A) drift check (ENG-A-XDOC-COST-001).",
                "Schedule-D manual citation vs Schedule-B lane upgrade check (R012 / ENG-A-CONS-001).",
                "Schedule-A vs Schedule-B structure reconciliation (ENG-A-XDOC-SCHED-001) with transparent manual fallback.",
                "Traffic/Pavement chapter length & lane configuration cross-check (ENG-A-XDOC-CHAP-001).",
                "BOQ Service Road/Slip Road/Separator lengths and 9 structure counts vs Schedules (ENG-B-UNIT-001).",
                "Stale corridor / lane-upgrade contamination scan across PDFs and PPTX (ENG-A-CONTAM-001).",
                "DXF CAD & vector PDF drawing callouts vs Schedules (ENG-A-CAD-001).",
            ],
            "limitations": [
                "Raster/orthoimagery PDF GAD drawings (span/pier dimensions) and Traffic MSA/CBR vs Pavement crust thickness remain unverified automatically.",
            ],
        },
    ]


def _build_known_gaps_and_fixes() -> dict[str, Any]:
    return {
        "recommended_fixes": [
            {
                "priority": "REMEDIATED (Priority 1 & 2)",
                "item": "Fixed skipped-rule 'passed: true' reporting & hardcoded fact_count=1",
                "detail": (
                    "projects.py now separates PASS / FAIL / NOT VERIFIABLE / NOT RUN; worker.py computes "
                    "authentic per-document fact counts and supports all 6 completeness states including 'Uploaded "
                    "but not processed' and 'Present but not verified'."
                ),
            },
            {
                "priority": "REMEDIATED (Priority 3)",
                "item": "Embedded authoritative IRC:SP:84-2019 & IRC:SP:23-1983 tables in Engine C",
                "detail": (
                    "Engine C now enforces IRC:SP:84-2019 Tables 2.1, 2.6, 2.7 and IRC:SP:23 parabolic K formulas "
                    "with unit validation (m/km, km/h) and terrain/lane applicability independently of DPR workbooks."
                ),
            },
            {
                "priority": "REMEDIATED (Priority 4 & 5)",
                "item": "Added Schedule-A/B, chapter & PDF drawing cross-checks + officer workflow & XLSX/DXF viewers",
                "detail": (
                    "Implemented ENG-A-XDOC-SCHED-001, ENG-A-XDOC-CHAP-001, PDF vector callouts in ENG-A-CAD-001, "
                    "dual-evidence BOQ structure counts in ENG-B-UNIT-001, Clarification requested state, officer "
                    "wording edits (PATCH /findings/{fid}), and XLSX/DXF inspection in EvidenceInspectorPdfJs."
                ),
            },
            {
                "priority": "Remaining Critical / High Gap",
                "item": "Expand Engine C beyond geometry & extract raster PDF GADs + Schedule-C",
                "detail": (
                    "Add IRC:37/IRC:58 pavement design rules, IRC:6 bridge rules, MoRTH 5th Rev clauses, Schedule-C "
                    "extractor, OCR/CV parser for raster PDF GAD dimension blocks, and native .dwg/.docx support."
                ),
            },
        ],
        "verified_test_runs": [
            {
                "suite": "Backend pytest (backend/tests)",
                "command": "python -m pytest -v --tb=short",
                "result": "36 passed, 1 skipped (test_live_postgres_rls_and_audit_trigger skipped without PostgreSQL test instance)",
            },
            {
                "suite": "NIRIKSHAK unit & harness tests (nirikshak/tests/test_nirikshak.py)",
                "command": "python -m unittest tests/test_nirikshak.py -v",
                "result": "5 passed (including 12/12 synthetic defect injection harness on sample bundle)",
            },
            {
                "suite": "Frontend Vitest suite (frontend/src/components/__tests__)",
                "command": "npm.cmd test",
                "result": "9 test files passed, 16 tests passed",
            },
            {
                "suite": "Static type, lint & production build verification",
                "command": "mypy dpr_auditai | ruff check dpr_auditai | tsc --noEmit | eslint src | next build",
                "result": "mypy: 0 issues (56 files); ruff: All checks passed in dpr_auditai & edited test files; tsc/eslint/next build: 0 errors",
            },
        ],
    }


def get_nhai_compliance_audit() -> dict[str, Any]:
    """Return the complete evidence-based NHAI Hackathon 8.0 compliance audit payload."""
    requirements = _build_requirements()
    characteristics = _build_characteristics()
    demo_requirements = _build_demo_requirements()
    extras = _build_known_gaps_and_fixes()

    yes_count = sum(1 for r in requirements if r["primary_status"] == "YES")
    no_count = sum(1 for r in requirements if r["primary_status"] == "NO")
    partial_count = sum(1 for r in requirements if r["display_status"] == "NO — PARTIALLY IMPLEMENTED")
    not_verified_count = sum(1 for r in requirements if r["display_status"] == "NO — NOT VERIFIED")

    return {
        "audit_title": "DPR-AuditAI — NHAI Innovation Hackathon 8.0 Compliance Audit",
        "team": "NextGenX",
        "verification_date": AUDIT_VERIFICATION_DATE,
        "disclaimer": (
            "Independent technical verification against the NHAI Innovation Hackathon 8.0 problem statement. "
            "Alignment with problem-statement requirements does not constitute official NHAI approval or certification."
        ),
        "summary": {
            "total_requirements": len(requirements),
            "yes_count": yes_count,
            "no_count": no_count,
            "partially_implemented_count": partial_count,
            "not_verified_count": not_verified_count,
            "characteristics_yes_count": sum(1 for c in characteristics if c["primary_status"] == "YES"),
            "characteristics_total": len(characteristics),
            "demo_yes_count": sum(1 for d in demo_requirements if d["primary_status"] == "YES"),
            "demo_total": len(demo_requirements),
        },
        "requirements": requirements,
        "characteristics": characteristics,
        "demo_requirements": demo_requirements,
        **extras,
    }


def render_nhai_compliance_markdown(audit: dict[str, Any] | None = None) -> str:
    """Render the NHAI compliance audit payload as an exportable Markdown report."""
    data = audit or get_nhai_compliance_audit()
    s = data["summary"]
    lines: list[str] = [
        f"# {data['audit_title']}",
        "",
        f"- **Team:** {data['team']}",
        f"- **Verification Date:** {data['verification_date']}",
        f"- **Disclaimer:** {data['disclaimer']}",
        "",
        "## Executive Summary",
        "",
        (
            f"Of the **{s['total_requirements']} official NHAI requirements**, **{s['yes_count']}** is "
            f"classified **YES — IMPLEMENTED AND VERIFIED** (Requirement 5: Automated Generation of Review "
            f"Observations) and **{s['no_count']}** are classified **NO — PARTIALLY IMPLEMENTED** "
            f"(Requirements 1, 2, 3, and 4; **0** are Not Verified). Across the **4 mandatory solution "
            f"characteristics**, **{s['characteristics_yes_count']}** of **4** are YES (Evidence Traceability, "
            f"Severity Classification, Source-Grounded Outputs, and Human-in-the-Loop Review). For the **2 mandatory "
            f"prototype demonstration capabilities**, Technical Schedule Validation is **YES** (for Schedule A/B/D, "
            f"TCS Schedule, Curve Reports) and Cross-Document Consistency Checking is **NO — PARTIALLY IMPLEMENTED**."
        ),
        "",
        "| Official NHAI Requirement | Status | Primary Evidence |",
        "| --- | --- | --- |",
    ]
    for r in data["requirements"]:
        lines.append(f"| {r['id']}: {r['title']} | {r['display_status']} | `{r['source_references'][0]}` |")

    lines.extend(["", "## Requirement-by-Requirement Assessment", ""])
    for r in data["requirements"]:
        lines.extend([
            f"- **{r['id']} — {r['title']}**: `{r['display_status']}` — {r['implementation_description']}",
        ])

    lines.extend(["", "## Sub-Requirement Assessment", ""])
    for r in data["requirements"]:
        lines.extend([
            f"### {r['id']} — {r['title']} ({r['display_status']})",
            "",
            f"- **Official Requirement:** {r['official_requirement']}",
            f"- **Last Verification Date:** `{r['last_verification_date']}`",
            "",
            "| Sub-Requirement | Status | Evidence & Gap Analysis |",
            "| --- | --- | --- |",
        ])
        for sr in r["sub_requirements"]:
            lines.append(f"| {sr['name']} | {sr['status']} | {sr['detail']} |")
        lines.append("")

    lines.extend(["## Technical Evidence", ""])
    for r in data["requirements"]:
        lines.append(f"### {r['id']} — {r['title']}")
        lines.append("")
        for ref in r["source_references"]:
            lines.append(f"- Source: `{ref}`")
        for te in r["test_evidence"]:
            lines.append(f"- Test: `{te}`")
        lines.append("")

    lines.extend(["### Verified Test Execution Results", ""])
    for tr in data["verified_test_runs"]:
        lines.append(f"- **{tr['suite']}** (`{tr['command']}`): {tr['result']}")

    lines.extend(["", "## Mandatory Solution Characteristics", ""])
    for ch in data["characteristics"]:
        lines.extend([
            f"### {ch['title']} — {ch['display_status']}",
            "",
            ch["summary"],
            "",
        ])
        for ref in ch["source_references"]:
            lines.append(f"- Source: `{ref}`")
        for mf in ch["missing_functionality"]:
            lines.append(f"- Missing: {mf}")
        lines.append("")

    lines.extend(["## Mandatory Hackathon Prototype Demonstration", ""])
    for dm in data["demo_requirements"]:
        lines.extend([
            f"### {dm['title']} — {dm['display_status']}",
            "",
            dm["summary"],
            "",
        ])
        for vc in dm["verified_capabilities"]:
            lines.append(f"- Verified: {vc}")
        for lim in dm["limitations"]:
            lines.append(f"- Limitation: {lim}")
        lines.append("")

    lines.extend(["## Known Gaps", ""])
    for r in data["requirements"]:
        if r["known_limitations"] or r["missing_functionality"]:
            lines.append(f"### {r['id']} — {r['title']}")
            lines.append("")
            for lim in r["known_limitations"]:
                lines.append(f"- Limitation: {lim}")
            for mf in r["missing_functionality"]:
                lines.append(f"- Missing: {mf}")
            lines.append("")

    lines.extend(["## Recommended Fixes", ""])
    lines.append("| Priority | Fix | Action |")
    lines.append("| --- | --- | --- |")
    for fx in data["recommended_fixes"]:
        lines.append(f"| {fx['priority']} | {fx['item']} | {fx['detail']} |")

    lines.extend([
        "",
        "## Final Assessment",
        "",
        (
            "DPR-AuditAI demonstrates a genuine, security-hardened, deterministic verification workbench "
            "with real document upload, encrypted Vault storage, Schedule-A/B/D & BOQ/Curve extraction, "
            "independent IRC:SP:84-2019 & IRC:SP:23-1983 geometric enforcement, truthful 4-state dashboard "
            "outcomes and 6-state completeness reporting, interactive PDF/XLSX/DXF evidence viewers, RBAC "
            "officer workflows (Accept/Reject/Clarification/Wording Edits), and cryptographic SHA-256 seals. "
            "However, Requirements 1–4 remain NO — PARTIALLY IMPLEMENTED because raster PDF GADs, Schedule-C, "
            "native .dwg/.docx formats, IRC:37/58 pavement design, IRC:6 bridge specs, and MoRTH 5th Rev "
            "material/specification clauses are not yet implemented."
        ),
        "",
    ])
    return "\n".join(lines)


def render_nhai_compliance_json(audit: dict[str, Any] | None = None) -> str:
    return json.dumps(audit or get_nhai_compliance_audit(), indent=2, ensure_ascii=False)
