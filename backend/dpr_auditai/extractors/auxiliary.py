"""Deterministic auxiliary extractors for .kmz (KML) and .pptx slide decks."""

from __future__ import annotations

import io
import zipfile
import xml.etree.ElementTree as ET
from typing import Any


def extract_kmz_coordinates(filename: str, data: bytes) -> dict[str, Any]:
    coords_count = 0
    placemarks: list[str] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            if not name.lower().endswith(".kml"):
                continue
            root = ET.fromstring(zf.read(name))
            for elem in root.iter():
                tag = elem.tag.split("}")[-1].lower()
                if tag == "name" and elem.text:
                    placemarks.append(elem.text.strip())
                elif tag == "coordinates" and elem.text:
                    pts = [p for p in elem.text.strip().split() if "," in p]
                    coords_count += len(pts)
    return {"filename": filename, "placemarks": placemarks[:50], "coordinate_points": coords_count}


def extract_pptx_text(filename: str, data: bytes) -> dict[str, Any]:
    slides: list[str] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        slide_names = sorted(
            n for n in zf.namelist()
            if n.startswith("ppt/slides/slide") and n.endswith(".xml")
        )
        for sname in slide_names:
            root = ET.fromstring(zf.read(sname))
            texts = [el.text.strip() for el in root.iter() if el.tag.endswith("}t") and el.text and el.text.strip()]
            slides.append(" ".join(texts))
    return {"filename": filename, "slide_count": len(slides), "slides": slides}
