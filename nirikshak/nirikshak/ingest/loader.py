"""Bundle ingestion.

A DPR is not one document, it is a bundle of documents that must agree with each
other. This module loads the bundle, gives every page a stable id, and exposes
the two things the rules need:

  * ``page.text``            page text
  * ``page.tables``          detected tables, each row keeping its bbox

Bounding boxes matter: they are what lets the reviewer click an observation and
land on the exact cell in the PDF.

Indexing 650 pages takes a few seconds, so the result is cached to disk and
invalidated when a file's size/mtime changes.
"""

from __future__ import annotations

import os
import json
import hashlib
import pickle
import tempfile
import zipfile
from dataclasses import dataclass, field
from typing import Optional, Iterable

import pymupdf

CACHE_VERSION = 3


# --------------------------------------------------------------------------
# Data classes
# --------------------------------------------------------------------------

@dataclass
class Table:
    page: int
    index: int
    bbox: tuple
    rows: list[list[str]]
    label: str = ""

    @property
    def header(self) -> list[str]:
        return self.rows[0] if self.rows else []

    def clean_rows(self) -> list[list[str]]:
        """Rows with empty trailing columns dropped and whitespace collapsed."""
        out = []
        for r in self.rows:
            cells = [" ".join((c or "").split()) for c in r]
            while cells and not cells[-1]:
                cells.pop()
            out.append(cells)
        return out

    def to_dict(self):
        return {"page": self.page, "index": self.index,
                "bbox": list(self.bbox), "rows": self.rows, "label": self.label}


@dataclass
class Page:
    number: int
    text: str = ""
    blocks: list = field(default_factory=list)
    tables: list = field(default_factory=list)


@dataclass
class Document:
    doc_id: str
    name: str
    path: str
    kind: str = "text"          # text | drawing | spreadsheet
    page_count: int = 0
    pages: dict = field(default_factory=dict)
    _full_text: Optional[str] = None

    def page(self, n: int) -> Optional[Page]:
        return self.pages.get(n)

    @property
    def full_text(self) -> str:
        if self._full_text is None:
            self._full_text = "\n".join(
                self.pages[i].text for i in sorted(self.pages)
            )
        return self._full_text

    def all_tables(self) -> list[Table]:
        out = []
        for i in sorted(self.pages):
            out.extend(self.pages[i].tables)
        return out

    def find(self, pattern, flags=0) -> list[tuple[int, str]]:
        """Return (page_number, line) for every line matching ``pattern``."""
        import re
        rx = re.compile(pattern, flags)
        hits = []
        for i in sorted(self.pages):
            for line in self.pages[i].text.split("\n"):
                if rx.search(line):
                    hits.append((i, line.strip()))
        return hits


class DocumentSet:
    def __init__(self, root: str, docs: list[Document]):
        self.root = root
        self.docs = docs

    def __iter__(self):
        return iter(self.docs)

    def __len__(self):
        return len(self.docs)

    def by_name(self, needle: str) -> Optional[Document]:
        needle = needle.lower()
        for d in self.docs:
            if needle in d.name.lower():
                return d
        return None

    def require(self, needle: str) -> Document:
        d = self.by_name(needle)
        if d is None:
            raise KeyError(f"document containing {needle!r} not found in bundle")
        return d

    def text_docs(self) -> list[Document]:
        return [d for d in self.docs if d.kind == "text"]

    @property
    def total_pages(self) -> int:
        return sum(d.page_count for d in self.docs)

    def summary(self) -> list[dict]:
        return [
            {"doc_id": d.doc_id, "name": d.name, "pages": d.page_count,
             "kind": d.kind, "size_mb": round(os.path.getsize(d.path) / 1e6, 2)}
            for d in self.docs
        ]


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

DRAWING_HINTS = ("plan & profile", "plan and profile", "furniture drawing", "gad")


def _kind_for(name: str) -> str:
    low = name.lower()
    if any(h in low for h in DRAWING_HINTS):
        return "drawing"
    return "text"


def _doc_id(name: str) -> str:
    slug = "".join(c.lower() if c.isalnum() else "-" for c in name)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")[:60]


def _cache_path(root: str) -> str:
    sig = []
    for dirpath, _, files in os.walk(root):
        for f in sorted(files):
            if f.lower().endswith(".pdf"):
                p = os.path.join(dirpath, f)
                sig.append(f"{p}:{os.path.getsize(p)}:{int(os.path.getmtime(p))}")
    h = hashlib.sha256(("\n".join(sorted(sig)) + str(CACHE_VERSION)).encode()).hexdigest()[:16]
    return os.path.join(root, f".nirikshak-cache-{h}.pkl")


def load_bundle(root: str, *, use_cache: bool = True,
                table_docs: Iterable[str] = ("schedule", "tcs schedule"),
                max_table_pages: int = 400) -> DocumentSet:
    """Load every PDF under ``root`` into a DocumentSet.

    ``table_docs`` selects which documents get table extraction (table detection
    is the expensive step and is pointless on drawing sheets).
    """
    cache = _cache_path(root)
    if use_cache and os.path.exists(cache):
        try:
            with open(cache, "rb") as f:
                data = pickle.load(f)
            docs = [Document(**d) for d in data["docs"]]
            return DocumentSet(root, docs)
        except Exception:
            pass  # stale/incompatible cache -> rebuild

    pdfs = []
    for dirpath, _, files in os.walk(root):
        for f in sorted(files):
            if f.lower().endswith(".pdf"):
                pdfs.append(os.path.join(dirpath, f))

    want_tables = [t.lower() for t in table_docs]
    docs: list[Document] = []

    for path in pdfs:
        name = os.path.basename(path)
        kind = _kind_for(name)
        doc = Document(doc_id=_doc_id(name), name=name, path=path, kind=kind)
        try:
            pdf = pymupdf.open(path)
        except Exception:
            doc.kind = "unreadable"
            docs.append(doc)
            continue

        doc.page_count = pdf.page_count
        do_tables = any(w in name.lower() for w in want_tables)
        budget = max_table_pages

        for i in range(pdf.page_count):
            page = pdf[i]
            txt = page.get_text("text") or ""
            blocks = []
            if kind == "text":
                for b in page.get_text("blocks"):
                    # b = (x0, y0, x1, y1, text, block_no, block_type)
                    blocks.append({
                        "bbox": [round(b[0], 1), round(b[1], 1), round(b[2], 1), round(b[3], 1)],
                        "text": " ".join((b[4] or "").split()),
                    })
            tables = []
            if do_tables and budget > 0 and len(txt.strip()) > 40:
                try:
                    found = page.find_tables()
                    for ti, t in enumerate(found.tables):
                        rows = [[("" if c is None else str(c)) for c in r] for r in t.extract()]
                        if len(rows) >= 2:
                            tables.append(Table(page=i + 1, index=ti,
                                                bbox=tuple(round(v, 1) for v in t.bbox),
                                                rows=rows))
                            budget -= 1
                except Exception:
                    pass
            doc.pages[i + 1] = Page(number=i + 1, text=txt, blocks=blocks, tables=tables)

        pdf.close()
        docs.append(doc)

    ds = DocumentSet(root, docs)
    if use_cache:
        try:
            with open(cache, "wb") as f:
                pickle.dump({"docs": [d.__dict__ for d in docs]}, f)
        except Exception:
            pass
    return ds


def default_bundle_dir(repo_root: str) -> str:
    """Resolve the DPR bundle directory from NIRIKSHAK_BUNDLE or repo samples."""
    env = os.environ.get("NIRIKSHAK_BUNDLE", "").strip()
    if env:
        return env
    return os.path.join(repo_root, "samples", "nh-753b-sample")


_ALLOWED_BUNDLE_EXTS = (".pdf", ".xlsx", ".xlsm")
_MAX_ZIP_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB uncompressed limit (supports 656+ MB Drive bundles)


def _safe_join(base_dir: str, rel_path: str) -> Optional[str]:
    """Resolve ``rel_path`` inside ``base_dir`` or return None on traversal."""
    norm = rel_path.replace("\\", "/").lstrip("/")
    if not norm or norm.endswith("/"):
        return None
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." or ":" in p for p in parts):
        return None
    if any(p.startswith("__MACOSX") or p.startswith(".") for p in parts):
        return None
    base_abs = os.path.abspath(base_dir)
    target = os.path.abspath(os.path.join(base_abs, *parts))
    if os.path.commonpath([base_abs, target]) != base_abs:
        return None
    return target


def stage_uploaded_files(
    files: Iterable[tuple[str, bytes]],
    dest_root: Optional[str] = None,
) -> str:
    """Persist uploaded PDF/Excel/ZIP files into a deterministic local folder.

    Returns the staged directory path ready for ``load_bundle`` and
    ``attach_spreadsheets``. Raises ``ValueError`` if no supported DPR files
    (.pdf, .xlsx, .xlsm) are found or if an archive exceeds safety bounds.
    """
    items = [(os.path.basename(name or "").strip(), data) for name, data in files]
    items = [(name, data) for name, data in items if name]
    if not items:
        raise ValueError("No files were uploaded.")

    hasher = hashlib.sha256()
    for name, data in sorted(items, key=lambda x: x[0]):
        hasher.update(name.encode("utf-8", errors="replace"))
        hasher.update(len(data).to_bytes(8, "big"))
        hasher.update(hashlib.sha256(data).digest())
    bundle_key = hasher.hexdigest()[:16]

    root_parent = dest_root or os.path.join(tempfile.gettempdir(), "nirikshak_uploads")
    target_dir = os.path.join(root_parent, bundle_key)
    marker = os.path.join(target_dir, ".ready")
    if os.path.isfile(marker):
        return target_dir

    os.makedirs(target_dir, exist_ok=True)
    staged_count = 0

    for name, data in items:
        low = name.lower()
        if low.endswith(".zip"):
            import io
            try:
                zf = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile as exc:
                raise ValueError(f"Invalid ZIP archive: {name}") from exc
            with zf:
                total_uncompressed = 0
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    total_uncompressed += info.file_size
                    if total_uncompressed > _MAX_ZIP_BYTES:
                        raise ValueError(f"ZIP archive {name} exceeds uncompressed size limit.")
                    dest = _safe_join(target_dir, info.filename)
                    if dest is None:
                        raise ValueError(f"Unsafe path in ZIP archive: {info.filename}")
                    if not dest.lower().endswith(_ALLOWED_BUNDLE_EXTS):
                        continue
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with zf.open(info, "r") as src, open(dest, "wb") as dst:
                        dst.write(src.read())
                    staged_count += 1
        elif low.endswith(_ALLOWED_BUNDLE_EXTS):
            dest = _safe_join(target_dir, name)
            if dest is None:
                raise ValueError(f"Unsafe filename: {name}")
            with open(dest, "wb") as dst:
                dst.write(data)
            staged_count += 1

    if staged_count == 0:
        raise ValueError("No .pdf, .xlsx, or .xlsm files found in the uploaded files.")

    with open(marker, "w", encoding="utf-8") as fh:
        fh.write("ok\n")
    return target_dir


def attach_spreadsheets(ds: DocumentSet, root: str) -> dict:
    """Read every .xlsx in the bundle into {sheet_name: rows}."""
    import openpyxl
    out = {}
    for dirpath, _, files in os.walk(root):
        for f in sorted(files):
            if not f.lower().endswith((".xlsx", ".xlsm")):
                continue
            path = os.path.join(dirpath, f)
            try:
                wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            except Exception:
                continue
            for sn in wb.sheetnames:
                ws = wb[sn]
                rows = []
                for row in ws.iter_rows(values_only=True):
                    rows.append(["" if v is None else v for v in row])
                out[f"{f}::{sn}"] = rows
            wb.close()
    return out
