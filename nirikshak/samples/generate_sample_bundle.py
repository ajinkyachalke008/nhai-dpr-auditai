"""Generate a synthetic NH-753B DPR sample bundle for NIRIKSHAK.

Outputs PDFs and Excel workbooks into ``samples/nh-753b-sample/`` matching
the document structures expected by ``nirikshak.extract.bundle`` and
``nirikshak.harness``.
"""

from __future__ import annotations

import os
from pathlib import Path

import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


OUT_DIR = Path(__file__).resolve().parent / "nh-753b-sample"


def _table_style() -> TableStyle:
    return TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])


def _build_pdf(filename: str, build_fn) -> None:
    doc = SimpleDocTemplate(str(OUT_DIR / filename), pagesize=A4,
                            leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = build_fn(styles)
    doc.build(story)


def _schedule_a(styles) -> list:
    s = []
    h2 = styles["Heading2"]
    body = styles["Normal"]

    s.append(Paragraph("Schedule-A (Site of the Project) — NH-753B", styles["Title"]))
    s.append(Spacer(1, 8))
    s.append(Paragraph(
        "1.1 Project Extent: Design Ch. 116+670 to 172+900 in the State of Gujarat.", body
    ))
    s.append(Paragraph(
        "Annex-I (Schedule-A) §1: The existing highway has a length of 56.355 km "
        "(from km 116/670 to km 173/025), GJ/MH Border - Sagbara - Dediapada - Netrang.", body
    ))
    s.append(PageBreak())

    # Page 2: Summary counts (states 20 minor bridges, 5 box culverts, 10 pipe culverts)
    s.append(Paragraph("2. Annex-I Summary of Existing Structures", h2))
    summary_rows = [
        ["Sr.", "Item", "Count"],
        ["1", "No. of Minor Bridges", "20"],
        ["2", "No. of Box Culverts", "5"],
        ["3", "No. of Pipe Culverts", "10"],
    ]
    s.append(Table(summary_rows, style=_table_style(), colWidths=[40, 260, 80]))
    s.append(PageBreak())

    # Page 3: Culvert inventory (5 box + 10 pipe = 15 rows)
    s.append(Paragraph("3. Annex-I Culvert Inventory", h2))
    culvert_rows = [["Sr.", "Chainage", "Culvert Type", "Nos", "Span (m)", "Remarks"]]
    for idx in range(1, 6):
        ch = 117 + idx * 3
        culvert_rows.append([str(idx), f"{ch}+200", "Box Culvert", "1", "3.0", "Retained"])
    for idx in range(6, 16):
        ch = 135 + (idx - 5) * 3
        culvert_rows.append([str(idx), f"{ch}+450", "Pipe Culvert", "1", "1.2", "HPC"])
    s.append(Table(culvert_rows, style=_table_style(), colWidths=[30, 80, 110, 40, 60, 120]))
    s.append(PageBreak())

    # Page 4: Minor bridge inventory (21 rows vs 20 stated -> triggers R006)
    s.append(Paragraph("4. Annex-I Minor Bridge Inventory", h2))
    bridge_rows = [["Sr.", "Chainage", "Type of Structure", "Span Arrangement", "Width (m)", "Remarks"]]
    for idx in range(1, 22):
        ch = 118 + idx * 2
        bridge_rows.append([str(idx), f"{ch}+100", "RCC Box Type", "2 x 10", "12.0", "Widening"])
    s.append(Table(bridge_rows, style=_table_style(), colWidths=[30, 75, 110, 95, 65, 95]))

    # Pages 5..18: Appendix A-I to A-III placeholders
    for pno in range(5, 19):
        s.append(PageBreak())
        s.append(Paragraph(f"Schedule-A Reference Sheet (Page {pno})", h2))
        s.append(Paragraph("Existing Right of Way and site details for NH-753B.", body))

    # Page 19: Empty Appendix A-IV -> triggers R001
    s.append(PageBreak())
    s.append(Paragraph("Appendix A-IV", h2))
    s.append(Paragraph("Design Chainage Corresponding to Existing Chainage", body))
    return s


def _schedule_b(styles) -> list:
    s = []
    h2 = styles["Heading2"]
    body = styles["Normal"]

    # Page 1
    s.append(Paragraph("Schedule-B (Development of the Project) — NH-753B", styles["Title"]))
    s.append(Paragraph(
        "Upgradation of existing 2-lane to 4-lane with paved shoulder configuration "
        "from Design Ch. 116+670 to 172+900 in Gujarat.", body
    ))
    s.append(PageBreak())

    # Page 2: Clearance specification table (omits PUP)
    s.append(Paragraph("2.6.2 Minimum Vertical and Horizontal Clearance", h2))
    spec_rows = [
        ["Type of Underpass", "Vertical Clearance (m)", "Horizontal Clearance (m)"],
        ["VUP", "5.50", "20.0"],
        ["LVUP", "4.00", "12.0"],
        ["SVUP", "4.00", "7.0"],
    ]
    s.append(Table(spec_rows, style=_table_style(), colWidths=[160, 140, 140]))
    s.append(PageBreak())

    # Page 3: VUP and LVUP tables
    s.append(Paragraph("2.6.3 VUP Structures", h2))
    vup_hdr = ["Sr.", "Chainage", "Width (m)", "Span Arrangement", "Clear Span", "Deck", "Vertical Clearance (m)", "Remarks"]
    vup_rows = [vup_hdr]
    for i, ch in enumerate(["121+300", "142+800", "163+400"], 1):
        vup_rows.append([str(i), ch, "12.00", "1 x 20", "20.0", "PSC", "5.50", "OK"])
    s.append(Table(vup_rows, style=_table_style(), colWidths=[25, 65, 50, 75, 50, 40, 85, 60]))
    s.append(Spacer(1, 16))

    s.append(Paragraph("2.6.4 LVUP Structures", h2))
    lvup_rows = [vup_hdr]
    for i, ch in enumerate(["129+100", "156+750"], 1):
        lvup_rows.append([str(i), ch, "12.00", "1 x 12", "12.0", "RCC", "4.00", "OK"])
    s.append(Table(lvup_rows, style=_table_style(), colWidths=[25, 65, 50, 75, 50, 40, 85, 60]))
    s.append(PageBreak())

    # Page 4: 12 PUPs (3.00 m clearance, widths 11.00..30.00 -> triggers R016 and R014)
    s.append(Paragraph("2.6.5 PUP Structures", h2))
    pup_rows = [vup_hdr]
    pup_widths = ["11.00", "12.00", "14.00", "15.00", "16.00", "18.00",
                  "20.00", "22.00", "24.00", "25.00", "28.00", "30.00"]
    for i, w in enumerate(pup_widths, 1):
        ch = f"{119 + i * 4}+250"
        pup_rows.append([str(i), ch, w, "1 x 7", "7.0", "Box", "3.00", "Cattle/Pedestrian"])
    s.append(Table(pup_rows, style=_table_style(), colWidths=[25, 65, 50, 75, 50, 40, 85, 60]))
    s.append(PageBreak())

    # Page 5: Flyover table (matching span arrangements)
    s.append(Paragraph("2.6.6 Flyovers", h2))
    fly_rows = [
        ["Sr.", "Chainage", "Deck Slab", "Span Arrangement", "Total Length (m)", "Remarks"],
        ["1", "125+500", "PSC Girder", "9x30", "270", "Junction Flyover"],
        ["2", "150+200", "PSC Girder", "4x30 + 4x35 + 4x30", "380", "Town Flyover"],
    ]
    s.append(Table(fly_rows, style=_table_style(), colWidths=[30, 75, 85, 130, 80, 95]))
    s.append(PageBreak())

    # Page 6: Service Road, Slip Road, Separator tables
    s.append(Paragraph("2.7.1 Service Road", h2))
    sr_rows = [
        ["Sr.", "Chainage From", "To", "Length (m)", "Paved Width (m)", "Total Length (m)", "Remarks"],
        ["1", "120+000", "123+000", "3000", "7.50", "3000", "LHS"],
        ["2", "140+000", "143+165", "3165", "7.50", "3165", "RHS"],
        ["", "TOTAL", "", "", "", "6165", ""],
    ]
    s.append(Table(sr_rows, style=_table_style(), colWidths=[25, 75, 70, 65, 75, 80, 65]))
    s.append(Spacer(1, 14))

    s.append(Paragraph("2.7.2 Slip Road", h2))
    slip_rows = [
        ["Sr.", "Chainage From", "To", "Length (m)", "Paved Width (m)", "Total Length (m)", "Remarks"],
        ["1", "124+000", "135+920", "11920", "7.50", "11920", "Both sides"],
        ["2", "148+000", "159+920", "11920", "7.50", "11920", "Both sides"],
        ["", "TOTAL", "", "", "", "23840", ""],
    ]
    s.append(Table(slip_rows, style=_table_style(), colWidths=[25, 75, 70, 65, 75, 80, 65]))
    s.append(Spacer(1, 14))

    s.append(Paragraph("2.7.3 Separator between Main Carriageway and Service Road", h2))
    sep_rows = [
        ["Sr.", "Chainage From", "To", "Length (m)", "Separator Width (m)", "Total Length (m)", "Remarks"],
        ["1", "120+000", "123+500", "3500", "1.50", "3500", "LHS"],
        ["2", "140+000", "143+405", "3405", "1.50", "3405", "RHS"],
        ["", "TOTAL", "", "", "", "6905", ""],
    ]
    s.append(Table(sep_rows, style=_table_style(), colWidths=[25, 75, 70, 65, 85, 80, 55]))
    s.append(PageBreak())

    # Page 7: Sharp curves requiring improvement
    s.append(Paragraph("2.3 Sharp Curve Improvement", h2))
    sc_rows = [
        ["Sr.", "From", "To", "Length (m)", "Deficiency", "Remarks"],
        ["1", "131+200", "131+600", "400", "Radius < 250 m", "Improved to 80 km/h"],
        ["2", "158+100", "158+500", "400", "Radius < 250 m", "Improved to 80 km/h"],
    ]
    s.append(Table(sc_rows, style=_table_style(), colWidths=[30, 80, 80, 75, 110, 110]))
    return s


def _schedule_c(styles) -> list:
    s = [
        Paragraph("Schedule-C (Project Facilities) — NH-753B", styles["Title"]),
        Spacer(1, 8),
        Paragraph("Project facilities include Toll Plaza at Ch. 138+500, Wayside Amenities, "
                  "Highway Nest, and Truck Lay-byes.", styles["Normal"]),
    ]
    return s


def _schedule_d(styles) -> list:
    s = [
        Paragraph("Schedule-D (Specifications and Standards) — NH-753B", styles["Title"]),
        Spacer(1, 8),
        Paragraph(
            'Clause 2(a): The project shall conform to IRC:SP:73-2018 (Manual of Specifications '
            'and Standards for Two Laning with Paved Shoulder), hereinafter referred to as "the manual".',
            styles["Normal"],
        ),
        PageBreak(),
        Paragraph("Annexure-I to Schedule-D", styles["Heading2"]),
        Paragraph(
            "Deviations and technical standards shall be governed by IRC:SP:84-2019 "
            "(Manual of Specifications and Standards for Four Laning of Highways).",
            styles["Normal"],
        ),
    ]
    return s


def _build_cost_and_tcs_xlsx() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "RECAPULATION SHEET (HAM)"
    ws.append(["Sr.", "Description", "Amount (Rs)"])

    sub_values = [
        650_000_000.0, 720_000_000.0, 540_000_000.0, 610_000_000.0,
        580_000_000.0, 620_000_000.0, 590_000_000.0, 610_000_000.0,
        595_000_000.0, 605_000_000.0, 595_000_000.0, 600_000_000.0,
        585_795_909.0,
    ]
    for i, val in enumerate(sub_values, 1):
        ws.append([str(i), f"Sub Estimate {i} - Highway Works", val])

    civil_total = sum(sub_values)
    cess = round(civil_total * 0.01, 2)
    total_a = round(civil_total + cess, 2)
    gst = round(total_a * 0.18, 2)
    ws.append(["", "Total Civil Cost", civil_total])
    ws.append(["", "Labour Cess @ 1%", cess])
    ws.append(["(A)", "Total Civil Cost incl. labour cess", total_a])
    ws.append(["", "GST @ 18% on Civil Cost", gst])

    tcs = wb.create_sheet("TCS Schedule")
    tcs.append(["Sr.", "From Chainage", "To Chainage", "Length (m)", "TCS No", "Lane Config", "Terrain"])
    # Covers 136+100 (136100) to 170+823 (170823) -> triggers R018 baseline & harness injection
    starts = [136100, 139500, 143000, 146500, 150000, 153500, 157000, 160500, 164000, 167500]
    ends =   [139500, 143000, 146500, 150000, 153500, 157000, 160500, 164000, 167500, 170823]
    for i, (a, b) in enumerate(zip(starts, ends), 1):
        tcs.append([i, a, b, b - a, f"TCS-{(i % 3) + 1}", "4-Lane", "Plain"])

    wb.save(OUT_DIR / "Cost Estimate - Road works (R4).xlsx")


def _build_curves_xlsx() -> None:
    wb = openpyxl.Workbook()

    hcr = wb.active
    hcr.title = "HCR Data"
    hcr.append(["No.", "Type", "Design Speed", "Radius", "Minimum Radius", "Minimum Radius Table", "Length"])
    for i in range(1, 11):
        hcr.append([f"HC-{i}", "Curve", "100 km/h", f"{450 + i * 25:.3f}m", "400.000m", "IRC:SP:84-2019", f"{220 + i * 10:.3f}m"])

    kval = wb.create_sheet("K Values")
    kval.append(["Design Speed", "Stopping Sight Distance", "Intermediate Sight Distance", "Overtaking Sight Distance", "Valley Curve"])
    kval.append(["80 km/h", 26.0, 50.0, 120.0, 22.0])
    kval.append(["100 km/h", 45.0, 85.0, 190.0, 35.0])
    kval.append(["120 km/h", 75.0, 130.0, 280.0, 52.0])

    vcr = wb.create_sheet("VCR")
    vcr.append(["PVI Station", "Profile Curve Type", "Design Speed", "Sight Distance", "K Value", "Profile Curve Len"])
    for i in range(1, 11):
        ctype = "Crest" if i % 2 else "Sag"
        k_val = 55.0 if ctype == "Crest" else 42.0
        vcr.append([f"{119 + i * 4}+500", ctype, "100 km/h", "SSD", k_val, "160.0m"])

    wb.save(OUT_DIR / "Curve Reports NH-753B.xlsx")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    _build_pdf("Schedule A (NH-753B).pdf", _schedule_a)
    _build_pdf("Schedule B (NH-753B).pdf", _schedule_b)
    _build_pdf("Schedule C (NH-753B).pdf", _schedule_c)
    _build_pdf("Schedule D (NH-753B).pdf", _schedule_d)
    _build_cost_and_tcs_xlsx()
    _build_curves_xlsx()
    print(f"Generated sample bundle in {OUT_DIR}")


if __name__ == "__main__":
    main()
