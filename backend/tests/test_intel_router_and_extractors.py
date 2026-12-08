"""Tests for Intel Router: OCR triggers, bounded XLSX, conditional ezdxf, and BOQ/alignment extractors."""

from __future__ import annotations

import io
import sys
import time

import openpyxl

from dpr_auditai.extractors.alignment import extract_alignment_curves
from dpr_auditai.extractors.boq import extract_boq_payload
from dpr_auditai.intel.router import (
    extract_dxf_conditional,
    read_xlsx_bounded,
    should_trigger_ocr,
)


def test_ocr_trigger_raster_area_and_density() -> None:
    # Scanned sheet with running header (>50 chars) but high raster ratio & sparse word density
    assert should_trigger_ocr(alnum_chars=80, raster_image_area_ratio=0.85, word_density_per_mpix=8.0) is True
    # Pure scanned page (<50 chars, >25% raster)
    assert should_trigger_ocr(alnum_chars=12, raster_image_area_ratio=0.60, word_density_per_mpix=2.0) is True
    # AutoCAD vector TCS page with dense selectable CAD labels + small logo
    assert should_trigger_ocr(alnum_chars=12000, raster_image_area_ratio=0.10, word_density_per_mpix=950.0) is False


def test_excel_trailing_space_blank_cutoff_and_formula_errors() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "HCR Data "  # trailing space like real Curve Reports NH-753B.xlsx
    ws.append(["No.", "Type", "Design Speed", "Radius", "Minimum Radius", "Start", "End"])
    ws.append(["1", "Curve", "100 km/h", "500.000m", "400.000m", "116+670.00m", "118+861.38m"])
    ws.append(["", "", "", "#VALUE!", "", "", ""])
    # Simulate huge trailing blank block (300 empty rows)
    for _ in range(300):
        ws.append([None, None, None, None])
    ws.cell(row=400, column=1, value="SHOULD_NOT_BE_REACHED")

    buf = io.BytesIO()
    wb.save(buf)

    t0 = time.perf_counter()
    scan = read_xlsx_bounded("Curve Reports NH-753B.xlsx", buf.getvalue(), max_consecutive_blank_rows=250)
    elapsed = time.perf_counter() - t0
    assert elapsed < 1.0
    assert "Curve Reports NH-753B.xlsx::HCR Data" in scan.sheets
    assert len(scan.formula_errors) == 1
    assert scan.formula_errors[0]["error"] == "#VALUE!"

    al = extract_alignment_curves(scan.sheets)
    assert len(al["curves"]) == 1
    assert al["curves"][0]["start_m"] == 116670
    assert al["curves"][0]["end_m"] == 118861


def test_conditional_ezdxf_skipped_when_absent_and_parses_when_present() -> None:
    sys.modules.pop("ezdxf", None)
    assert extract_dxf_conditional("Schedule A.pdf", b"%PDF-1.4") is None
    assert "ezdxf" not in sys.modules

    import ezdxf
    doc = ezdxf.new()
    doc.layers.add("CL_ALIGN", color=5)
    doc.layers.add("STRUCT_ANNO", color=1)
    msp = doc.modelspace()
    msp.add_line((0, 0), (100, 0), dxfattribs={"layer": "CL_ALIGN"})
    msp.add_lwpolyline([(0, 10), (50, 20), (100, 10)], dxfattribs={"layer": "CL_ALIGN"})
    msp.add_text("VUP @ 121+300", dxfattribs={"layer": "STRUCT_ANNO", "insert": (25, 15)})
    msp.add_mtext("FLYOVER CH 150+200", dxfattribs={"layer": "STRUCT_ANNO", "insert": (75, 15)})
    sbuf = io.StringIO()
    doc.write(sbuf)
    res = extract_dxf_conditional("alignment.dxf", sbuf.getvalue().encode("utf-8"))
    assert res is not None and res["entity_count"] == 4
    assert len(res["vector_paths"]) == 2
    assert res["bounds"] is not None
    assert 121300 in res["detected_chainages_m"]
    assert 150200 in res["detected_chainages_m"]
    assert any(p["structure_hint"] == "VUP" for p in res["detected_structure_pins"])
    assert any(l["name"] == "STRUCT_ANNO" for l in res["layers"])


def test_optional_docling_and_paddleocr_installed() -> None:
    import docling
    import paddleocr
    assert docling is not None and paddleocr is not None


def test_boq_recap_wide_columns_and_duplicate_sheets() -> None:
    sheets = {
        "Cost.xlsx::RECAP (HAM)": [
            ["Sr.", "Sub Estimate", "", "Old Amount", "Amount (Rs)"],
            ["1", "Sub Estimate 1 - Road Works", "", 100.0, 1000.0],
            ["2", "Sub Estimate 2 - Structures", "", 200.0, 2000.0],
            ["", "Total Civil Cost", "", 0.0, 3000.0],
            ["", "Labour Cess @ 1%", "", 0.0, 30.0],
            ["", "Utility Shifting Excl GST", "", 0.0, 500.0],
            ["(A)", "Total Civil Cost incl. labour cess", "", 0.0, 3530.0],
            ["", "GST @ 18%", "", 0.0, 635.40],
        ],
        "Cost.xlsx::Minor Bridge": [["Desc", "Unit", "Qty", "Rate", "Amount"]],
        "Cost.xlsx::Minor Bridge (2)": [["Desc", "Unit", "Qty", "Rate", "Amount"]],
    }
    boq = extract_boq_payload(sheets, project_type="HAM")
    assert boq.recap_sheet == "RECAP (HAM)"
    assert sum(v for _, v in boq.sub_estimates) == 3000.0
    assert boq.utility_shifting == 500.0
    assert boq.total_a == 3530.0
    assert boq.gst == 635.40
    assert ("Minor Bridge", "Minor Bridge (2)") in boq.duplicate_sheet_pairs
