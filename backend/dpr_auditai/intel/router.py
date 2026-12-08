"""Deterministic Document Intelligence Router (Improvement 3)."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import openpyxl
import pymupdf

from ..core.nirikshak_bridge import ensure_nirikshak_on_path
from ..core.spatial import parse_chainage

ensure_nirikshak_on_path()
from nirikshak.ingest.loader import Document, DocumentSet, Page, Table, _doc_id, _kind_for  # noqa: E402

EXCEL_ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#N/A", "#NAME?", "#NUM!")


@dataclass
class SheetScanResult:
    sheets: dict[str, list[list[Any]]] = field(default_factory=dict)
    raw_names: dict[str, str] = field(default_factory=dict)
    formula_errors: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class PdfExtractionMeta:
    doc_id: str
    page_count: int
    ocr_pages: list[int] = field(default_factory=list)
    mean_ocr_conf: Optional[float] = None
    unreadable: bool = False
    error: Optional[str] = None
    large_drawing_lazy: bool = False


def should_trigger_ocr(
    alnum_chars: int,
    raster_image_area_ratio: float,
    word_density_per_mpix: float,
) -> bool:
    """Trigger OCR only on genuinely scanned/image-dominant pages, skipping vector CAD drawings."""
    return (alnum_chars < 50 and raster_image_area_ratio > 0.25) or (
        raster_image_area_ratio > 0.70 and word_density_per_mpix < 15.0
    )


def _page_raster_stats(page: pymupdf.Page, text: str) -> tuple[int, float, float]:
    alnum_chars = sum(1 for ch in text if ch.isalnum())
    rect = page.rect
    page_area = max(float(rect.width * rect.height), 1.0)
    raster_area = 0.0
    try:
        for img_info in page.get_image_info(xrefs=False):
            bbox = img_info.get("bbox")
            if bbox and len(bbox) == 4:
                w = max(0.0, float(bbox[2]) - float(bbox[0]))
                h = max(0.0, float(bbox[3]) - float(bbox[1]))
                raster_area += w * h
    except Exception:
        raster_area = 0.0
    raster_ratio = min(1.0, raster_area / page_area)
    mpix = max((rect.width * rect.height) / 1_000_000.0, 0.05)
    word_density = len(text.split()) / mpix
    return alnum_chars, raster_ratio, word_density


def _paddle_ocr_fallback(page: pymupdf.Page, ocr_engine: Any = None) -> tuple[str, float]:
    """Run PaddleOCR when available (injected or lazily imported); return ('', 0.0) if absent."""
    if ocr_engine is None:
        try:
            from paddleocr import PaddleOCR
            ocr_engine = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        except Exception:
            return "", 0.0
    pix = page.get_pixmap(dpi=150, alpha=False)
    res = ocr_engine.ocr(pix.tobytes("png"), cls=True)
    lines: list[str] = []
    confs: list[float] = []
    for block in res or []:
        for item in block or []:
            if len(item) >= 2 and isinstance(item[1], (list, tuple)) and len(item[1]) >= 2:
                lines.append(str(item[1][0]))
                confs.append(float(item[1][1]))
    mean_conf = sum(confs) / len(confs) if confs else 0.0
    return "\n".join(lines), mean_conf


def _pdfplumber_tables(data: bytes, page_idx_0: int) -> list[Table]:
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pg = pdf.pages[page_idx_0]
            extracted = pg.extract_tables() or []
            out: list[Table] = []
            for ti, raw_rows in enumerate(extracted):
                rows = [[("" if c is None else str(c)) for c in r] for r in raw_rows]
                if len(rows) >= 2:
                    out.append(Table(page=page_idx_0 + 1, index=ti, bbox=(0.0, 0.0, float(pg.width), float(pg.height)), rows=rows))
            return out
    except Exception:
        return []


def extract_pdf_document(
    doc_name: str,
    data: bytes,
    *,
    doc_id: Optional[str] = None,
    ocr_fn: Optional[Callable[[pymupdf.Page], tuple[str, float]]] = None,
    large_pdf_bytes_threshold: int = 50 * 1024 * 1024,
) -> tuple[Document, PdfExtractionMeta]:
    """Extract PDF pages, blocks, and tables with OCR and large-drawing lazy bounds."""
    did = doc_id or _doc_id(doc_name)
    kind = _kind_for(doc_name)
    doc = Document(doc_id=did, name=doc_name, path=f"vault://{did}", kind=kind)
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        doc.kind = "unreadable"
        return doc, PdfExtractionMeta(doc_id=did, page_count=0, unreadable=True, error=str(exc))

    doc.page_count = pdf.page_count
    is_large = len(data) > large_pdf_bytes_threshold
    want_tables = any(w in doc_name.lower() for w in ("schedule", "tcs", "report")) and not is_large
    max_pages_scan = min(pdf.page_count, 15) if is_large else pdf.page_count

    ocr_pages: list[int] = []
    ocr_confs: list[float] = []

    for i in range(max_pages_scan):
        page = pdf[i]
        txt = page.get_text("text") or ""
        alnum_chars, raster_ratio, word_density = _page_raster_stats(page, txt)

        if should_trigger_ocr(alnum_chars, raster_ratio, word_density):
            ocr_pages.append(i + 1)
            ocr_text, conf = ocr_fn(page) if ocr_fn else _paddle_ocr_fallback(page)
            if ocr_text.strip():
                txt = f"{txt}\n{ocr_text}".strip()
                ocr_confs.append(conf)
            else:
                ocr_confs.append(0.0)

        blocks = []
        if kind in ("text", "drawing"):
            for b in page.get_text("blocks")[:200]:
                blocks.append({
                    "bbox": [round(b[0], 1), round(b[1], 1), round(b[2], 1), round(b[3], 1)],
                    "text": " ".join((b[4] or "").split()),
                })

        tables: list[Table] = []
        if want_tables and len(txt.strip()) > 40:
            try:
                found = page.find_tables()
                for ti, t in enumerate(found.tables):
                    rows = [[("" if c is None else str(c)) for c in r] for r in t.extract()]
                    if len(rows) >= 2:
                        tables.append(Table(
                            page=i + 1,
                            index=ti,
                            bbox=tuple(round(v, 1) for v in t.bbox),
                            rows=rows,
                        ))
            except Exception:
                tables = []
            if not tables and ("schedule" in doc_name.lower() or "table" in txt.lower()):
                tables = _pdfplumber_tables(data, i)

        doc.pages[i + 1] = Page(number=i + 1, text=txt, blocks=blocks, tables=tables)

    pdf.close()
    mean_conf = (sum(ocr_confs) / len(ocr_confs)) if ocr_confs else None
    meta = PdfExtractionMeta(
        doc_id=did,
        page_count=doc.page_count,
        ocr_pages=ocr_pages,
        mean_ocr_conf=mean_conf,
        large_drawing_lazy=is_large,
    )
    return doc, meta


def read_xlsx_bounded(
    workbook_name: str,
    data: bytes,
    *,
    max_consecutive_blank_rows: int = 250,
    max_rows_per_sheet: int = 25_000,
) -> SheetScanResult:
    """Read XLSX safely: strip sheet names, stop on blank runs, and capture Excel error tokens."""
    res = SheetScanResult()
    wb_val = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        for raw_name in wb_val.sheetnames:
            clean_name = raw_name.strip()
            ws = wb_val[raw_name]
            rows: list[list[Any]] = []
            blank_streak = 0
            for r_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                if r_idx > max_rows_per_sheet:
                    break
                vals = ["" if v is None else v for v in row]
                if all(str(v).strip() == "" for v in vals):
                    blank_streak += 1
                    if blank_streak >= max_consecutive_blank_rows:
                        break
                    continue
                blank_streak = 0
                # Trim trailing empty cells per row
                while vals and str(vals[-1]).strip() == "":
                    vals.pop()
                for c_idx, cell_val in enumerate(vals):
                    sval = str(cell_val).strip()
                    if any(tok in sval for tok in EXCEL_ERROR_TOKENS):
                        res.formula_errors.append({
                            "workbook": workbook_name,
                            "sheet": clean_name,
                            "row": r_idx,
                            "col_idx": c_idx,
                            "error": sval,
                        })
                rows.append(vals)
            key = f"{workbook_name}::{clean_name}"
            res.sheets[key] = rows
            res.raw_names[key] = raw_name
    finally:
        wb_val.close()
    return res


_DXF_STRUCT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bLVUP\b", re.I), "LVUP"),
    (re.compile(r"\bSVUP\b", re.I), "SVUP"),
    (re.compile(r"\bVUP\b", re.I), "VUP"),
    (re.compile(r"\bPUP\b", re.I), "PUP"),
    (re.compile(r"\bFLY\s*OVER\b|\bFLYOVER\b", re.I), "FLYOVER"),
    (re.compile(r"\bR\.?O\.?B\.?\b", re.I), "ROB"),
    (re.compile(r"MAJOR\s*BRIDGE|\bMJB\b", re.I), "MAJOR_BRIDGE"),
    (re.compile(r"MINOR\s*BRIDGE|\bMNB\b", re.I), "MINOR_BRIDGE"),
    (re.compile(r"BOX\s*CULVERT", re.I), "BOX_CULVERT"),
    (re.compile(r"PIPE\s*CULVERT|HPC\b", re.I), "PIPE_CULVERT"),
    (re.compile(r"\bTCS\b", re.I), "TCS"),
]


def _clean_dxf_text(raw: str) -> str:
    txt = re.sub(r"\\[A-Za-z][^;]*;", "", raw or "")
    txt = txt.replace("\\P", " ").replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", txt).strip()


def _detect_dxf_structure_hint(text: str) -> Optional[str]:
    for rx, label in _DXF_STRUCT_PATTERNS:
        if rx.search(text):
            return label
    return None


def _downsample_xy(pts: list[list[float]], max_pts: int = 40) -> list[list[float]]:
    if len(pts) <= max_pts:
        return pts
    step = (len(pts) - 1) / float(max_pts - 1)
    sampled = [pts[int(round(i * step))] for i in range(max_pts - 1)]
    sampled.append(pts[-1])
    return sampled


def extract_dxf_conditional(filename: str, data: bytes) -> Optional[dict[str, Any]]:
    """Load ezdxf strictly conditionally when an actual .dxf file is supplied."""
    if not filename.lower().endswith(".dxf"):
        return None
    import ezdxf

    doc = ezdxf.read(io.StringIO(data.decode("utf-8", errors="replace")))
    msp = doc.modelspace()

    layer_counts: dict[str, int] = {}
    layer_colors: dict[str, int] = {}
    for layer in doc.layers:
        lname = str(layer.dxf.name)
        layer_colors[lname] = int(getattr(layer.dxf, "color", 7) or 7)

    vector_paths: list[dict[str, Any]] = []
    cad_annotations: list[dict[str, Any]] = []
    detected_chainages: set[int] = set()
    detected_pins: list[dict[str, Any]] = []
    xs: list[float] = []
    ys: list[float] = []

    def _track_pt(x: float, y: float) -> list[float]:
        rx, ry = round(float(x), 3), round(float(y), 3)
        xs.append(rx)
        ys.append(ry)
        return [rx, ry]

    entity_count = 0
    for ent in msp:
        ent_any: Any = ent
        entity_count += 1
        etype = ent.dxftype()
        lname = str(getattr(ent.dxf, "layer", "0") or "0")
        layer_counts[lname] = layer_counts.get(lname, 0) + 1

        if etype == "LINE" and len(vector_paths) < 250:
            s = ent.dxf.start
            e = ent.dxf.end
            vector_paths.append({
                "layer": lname,
                "closed": False,
                "points": [_track_pt(s.x, s.y), _track_pt(e.x, e.y)],
            })
        elif etype == "LWPOLYLINE" and len(vector_paths) < 250:
            raw_pts = [_track_pt(pt[0], pt[1]) for pt in ent_any.get_points("xy")]
            if len(raw_pts) >= 2:
                vector_paths.append({
                    "layer": lname,
                    "closed": bool(getattr(ent, "closed", False)),
                    "points": _downsample_xy(raw_pts),
                })
        elif etype == "POLYLINE" and len(vector_paths) < 250:
            raw_pts = [_track_pt(v.dxf.location.x, v.dxf.location.y) for v in ent_any.vertices]
            if len(raw_pts) >= 2:
                vector_paths.append({
                    "layer": lname,
                    "closed": bool(getattr(ent, "is_closed", False)),
                    "points": _downsample_xy(raw_pts),
                })
        elif etype == "CIRCLE" and len(vector_paths) < 250:
            c = ent.dxf.center
            r = float(getattr(ent.dxf, "radius", 0.0) or 0.0)
            if r > 0:
                pts = [
                    _track_pt(c.x - r, c.y),
                    _track_pt(c.x, c.y + r),
                    _track_pt(c.x + r, c.y),
                    _track_pt(c.x, c.y - r),
                ]
                vector_paths.append({"layer": lname, "closed": True, "points": pts})
        elif etype in ("TEXT", "MTEXT") and len(cad_annotations) < 300:
            raw_txt = ent.plain_text() if etype == "MTEXT" and hasattr(ent, "plain_text") else str(getattr(ent.dxf, "text", "") or "")
            cleaned = _clean_dxf_text(raw_txt)
            if not cleaned:
                continue
            ins = getattr(ent.dxf, "insert", None)
            pt = _track_pt(ins.x, ins.y) if ins is not None else [0.0, 0.0]
            ch = parse_chainage(cleaned)
            hint = _detect_dxf_structure_hint(cleaned)
            if ch is not None:
                detected_chainages.add(ch)
            ann = {
                "text": cleaned[:160],
                "layer": lname,
                "x": pt[0],
                "y": pt[1],
                "chainage_m": ch,
                "structure_hint": hint,
            }
            cad_annotations.append(ann)
            if (ch is not None or hint is not None) and len(detected_pins) < 150:
                detected_pins.append(ann)

    bounds = (
        {"min_x": min(xs), "min_y": min(ys), "max_x": max(xs), "max_y": max(ys)}
        if xs and ys
        else None
    )
    layers_summary = [
        {"name": k, "entity_count": v, "color": layer_colors.get(k, 7)}
        for k, v in sorted(layer_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:50]
    ]

    return {
        "filename": filename,
        "entity_count": entity_count,
        "layers": layers_summary,
        "bounds": bounds,
        "vector_paths": vector_paths,
        "cad_annotations": cad_annotations,
        "detected_chainages_m": sorted(detected_chainages)[:200],
        "detected_structure_pins": detected_pins,
    }


class IntelRouter:
    """Routes a registered bundle of decrypted document payloads into typed DocumentSet + sheets."""

    def process_bundle(
        self,
        docs_payload: list[tuple[str, str, bytes]],  # (doc_id, filename, raw_bytes)
        *,
        ocr_fn: Optional[Callable[[pymupdf.Page], tuple[str, float]]] = None,
    ) -> dict[str, Any]:
        pdf_docs: list[Document] = []
        pdf_metas: dict[str, PdfExtractionMeta] = {}
        pdf_table_counts: dict[str, int] = {}
        sheets: dict[str, list[list[Any]]] = {}
        formula_errors: list[dict[str, Any]] = []
        dxf_results: list[dict[str, Any]] = []
        doc_errors: dict[str, str] = {}

        for did, fname, blob in docs_payload:
            low = fname.lower()
            if low.endswith(".pdf"):
                try:
                    doc, meta = extract_pdf_document(fname, blob, doc_id=did, ocr_fn=ocr_fn)
                    pdf_docs.append(doc)
                    pdf_metas[did] = meta
                    pdf_table_counts[did] = sum(len(pg.tables) for pg in doc.pages.values())
                except Exception as exc:
                    doc_errors[did] = f"PDF processing failed: {type(exc).__name__}: {exc}"
            elif low.endswith((".xlsx", ".xlsm")):
                try:
                    scan = read_xlsx_bounded(fname, blob)
                    sheets.update(scan.sheets)
                    formula_errors.extend(scan.formula_errors)
                except Exception as exc:
                    doc_errors[did] = f"Workbook processing failed: {type(exc).__name__}: {exc}"
            elif low.endswith(".dxf"):
                try:
                    dxf_res = extract_dxf_conditional(fname, blob)
                    if dxf_res is not None:
                        dxf_results.append(dxf_res)
                except Exception as exc:
                    doc_errors[did] = f"DXF processing failed: {type(exc).__name__}: {exc}"

        return {
            "document_set": DocumentSet(root="vault://", docs=pdf_docs),
            "pdf_metas": pdf_metas,
            "pdf_table_counts": pdf_table_counts,
            "sheets": sheets,
            "formula_errors": formula_errors,
            "dxf_results": dxf_results,
            "doc_errors": doc_errors,
        }
