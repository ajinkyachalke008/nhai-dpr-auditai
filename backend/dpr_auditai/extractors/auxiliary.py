"""Deterministic auxiliary extractors for .kmz (KML) and .pptx slide decks."""

from __future__ import annotations

import io
import math
import xml.etree.ElementTree as ET
import zipfile
from typing import Any


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two WGS-84 coordinates in kilometres."""
    r_km = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lambda / 2.0) ** 2)
    return 2.0 * r_km * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def _downsample_points(points: list[list[float]], max_points: int = 250) -> list[list[float]]:
    if len(points) <= max_points:
        return points
    step = (len(points) - 1) / float(max_points - 1)
    sampled = [points[int(round(i * step))] for i in range(max_points - 1)]
    sampled.append(points[-1])
    return sampled


def _parse_coord_tokens(raw_text: str) -> list[list[float]]:
    pts: list[list[float]] = []
    for token in raw_text.strip().split():
        parts = token.split(",")
        if len(parts) < 2:
            continue
        try:
            lon = float(parts[0])
            lat = float(parts[1])
        except ValueError:
            continue
        if -180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0:
            pts.append([round(lon, 6), round(lat, 6)])
    return pts


def extract_kmz_coordinates(filename: str, data: bytes) -> dict[str, Any]:
    """Extract KMZ/KML placemarks, downsampled tracks, markers, and cumulative Haversine km."""
    coords_count = 0
    placemarks: list[str] = []
    tracks: list[dict[str, Any]] = []
    markers: list[dict[str, Any]] = []
    total_length_km = 0.0

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            if not name.lower().endswith(".kml"):
                continue
            try:
                root = ET.fromstring(zf.read(name))
            except ET.ParseError:
                continue

            for elem in root.iter():
                tag = elem.tag.split("}")[-1].lower()
                if tag != "placemark":
                    continue
                pm_name = ""
                for child in elem.iter():
                    ctag = child.tag.split("}")[-1].lower()
                    if ctag == "name" and child.text and not pm_name:
                        pm_name = child.text.strip()
                        placemarks.append(pm_name)
                    elif ctag == "coordinates" and child.text:
                        pts = _parse_coord_tokens(child.text)
                        coords_count += len(pts)
                        if len(pts) == 1 and len(markers) < 100:
                            markers.append(
                                {
                                    "name": pm_name or f"Point {len(markers) + 1}",
                                    "lon": pts[0][0],
                                    "lat": pts[0][1],
                                }
                            )
                        elif len(pts) >= 2:
                            seg_km = sum(
                                _haversine_km(pts[i - 1][1], pts[i - 1][0], pts[i][1], pts[i][0])
                                for i in range(1, len(pts))
                            )
                            total_length_km += seg_km
                            tracks.append(
                                {
                                    "name": pm_name or f"Track {len(tracks) + 1}",
                                    "length_km": round(seg_km, 3),
                                    "points": _downsample_points(pts),
                                }
                            )

    return {
        "filename": filename,
        "placemarks": placemarks[:50],
        "coordinate_points": coords_count,
        "length_km": round(total_length_km, 3),
        "tracks": tracks[:20],
        "markers": markers[:100],
    }


def extract_pptx_text(filename: str, data: bytes) -> dict[str, Any]:
    """Extract ordered slide text from PPTX archives cleanly."""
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
