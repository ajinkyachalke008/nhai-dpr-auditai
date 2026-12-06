"""Shared PyMuPDF + Pillow evidence rendering for HTTP endpoints and memo exports."""

from __future__ import annotations

import io
from typing import Any, Literal, Mapping, Optional, Sequence

import pymupdf
from PIL import Image, ImageDraw


def render_pdf_evidence_png(
    pdf_bytes: bytes,
    page_no: int,
    bbox: Optional[Sequence[float]] = None,
    *,
    mode: Literal["page", "crop"] = "page",
    dpi: int = 140,
) -> bytes:
    """Render a PDF page to PNG with translucent highlight + red bbox outline, optionally cropped."""
    pdf = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_no < 1 or page_no > pdf.page_count:
            raise IndexError(f"Page {page_no} out of bounds (1..{pdf.page_count})")
        pg = pdf[page_no - 1]
        scale = dpi / 72.0
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    finally:
        pdf.close()

    if bbox and len(bbox) == 4:
        draw = ImageDraw.Draw(img, "RGBA")
        x0, y0, x1, y1 = [float(v) * scale for v in bbox]
        draw.rectangle(
            [x0 - 4, y0 - 4, x1 + 4, y1 + 4],
            fill=(255, 214, 0, 75),
            outline=(200, 30, 30, 255),
            width=3,
        )
        if mode == "crop":
            cx0 = max(0, int(x0 - 120))
            cy0 = max(0, int(y0 - 90))
            cx1 = min(img.width, int(x1 + 120))
            cy1 = min(img.height, int(y1 + 90))
            img = img.crop((cx0, cy0, cx1, cy1))

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def render_evidence_crop_for_finding(
    evidence_items: Sequence[Mapping[str, Any]],
    pdf_loader: Any,
    *,
    dpi: int = 110,
) -> Optional[bytes]:
    """Render a highlighted PNG crop for the first PDF-backed evidence item of a finding."""
    for ev in evidence_items:
        doc_name = str(ev.get("document_name") or "")
        page_no = ev.get("page")
        if not doc_name.lower().endswith(".pdf") or not page_no:
            continue
        pdf_bytes = pdf_loader(doc_name)
        if not pdf_bytes:
            continue
        try:
            return render_pdf_evidence_png(
                pdf_bytes,
                int(page_no),
                bbox=ev.get("bbox"),
                mode="crop",
                dpi=dpi,
            )
        except Exception:
            continue
    return None
