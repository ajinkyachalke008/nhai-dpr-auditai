"""Deterministic Document Intelligence Router (Improvement 3)."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import openpyxl
import pymupdf

from ..core.nirikshak_bridge import ensure_nirikshak_on_path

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
        if kind == "text":
            for b in page.get_text("blocks"):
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


def extract_dxf_conditional(filename: str, data: bytes) -> Optional[dict[str, Any]]:
    """Load ezdxf strictly conditionally when an actual .dxf file is supplied."""
    if not filename.lower().endswith(".dxf"):
        return None
    import ezdxf
    doc = ezdxf.read(io.StringIO(data.decode("utf-8", errors="replace")))
    msp = doc.modelspace()
    return {"filename": filename, "entity_count": len(msp)}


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
        sheets: dict[str, list[list[Any]]] = {}
        formula_errors: list[dict[str, Any]] = []
        dxf_results: list[dict[str, Any]] = []

        for did, fname, blob in docs_payload:
            low = fname.lower()
            if low.endswith(".pdf"):
                doc, meta = extract_pdf_document(fname, blob, doc_id=did, ocr_fn=ocr_fn)
                pdf_docs.append(doc)
                pdf_metas[did] = meta
            elif low.endswith((".xlsx", ".xlsm")):
                scan = read_xlsx_bounded(fname, blob)
                sheets.update(scan.sheets)
                formula_errors.extend(scan.formula_errors)
            elif low.endswith(".dxf"):
                dxf_res = extract_dxf_conditional(fname, blob)
                if dxf_res is not None:
                    dxf_results.append(dxf_res)

        return {
            "document_set": DocumentSet(root="vault://", docs=pdf_docs),
            "pdf_metas": pdf_metas,
            "sheets": sheets,
            "formula_errors": formula_errors,
            "dxf_results": dxf_results,
        }
