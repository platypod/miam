"""Reading places exported from Google (Takeout) and Mapstr.

Takeout: "Saved Places.json" (GeoJSON) and one CSV per list, with neither address nor
position, and headers in the account's language: "Titre,Note,URL,Tags,Commentaire".
Mapstr: a CSV (stars, comments) and a GeoJSON (positions) describing the same places.
"""

import csv
import io
import json
import zipfile
from pathlib import PurePosixPath
from typing import Any

import names
import place_links

MAX_BYTES = 30_000_000
MAX_PLACES = 5000
TO_TRY = {names.plain(n) for n in (
    "want to go", "to try", "à essayer", "à tester", "à visiter", "à découvrir", "envie d'y aller", "envies")}
FAVOURITE = {names.plain(n) for n in (
    "favorites", "favourites", "favorite places", "favourite places", "favoris", "lieux favoris",
    "adresses favorites", "coups de cœur", "coup de cœur")}
# Names Google gives its own files: not lists the person made, so not worth a tag.
_UNNAMED = {names.plain(n) for n in (
    "saved places", "adresses enregistrées", "lieux enregistrés", "vos adresses enregistrées", "mapstr")}


class Unreadable(Exception):
    pass


def _text(value: Any, limit: int = 500) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def _position(lat: Any, lon: Any) -> dict:
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return {}
    # Google writes 0, 0 for "no position".
    return {"lat": lat, "lon": lon} if abs(lat) <= 90 and abs(lon) <= 180 and (lat or lon) else {}


def _place(name: str, *, address: str = "", notes: str = "", url: str = "", tags: list[str] = (),
           rating: Any = None, position: dict | None = None) -> dict | None:
    link = place_links.parse(url)
    position = position or {k: link[k] for k in ("lat", "lon") if k in link}
    name = name or link.get("name", "") or address
    if not name:
        return None
    try:
        stars = round(float(rating) * 2) / 2
    except (TypeError, ValueError, OverflowError):
        stars = 0
    plain = {names.plain(t): t for t in tags if t}
    return {
        "name": name[:200], "address": address, "notes": notes[:20000],
        "source_url": url if url.lower().startswith(("http://", "https://")) and len(url) <= 2000 else None,
        "lat": position.get("lat"), "lon": position.get("lon"),
        "rating": stars if 0.5 <= stars <= 5 else None,
        # None: the file does not say, the person will.
        "status": "to_try" if TO_TRY & set(plain) else None,
        "favourite": bool(FAVOURITE & set(plain)),
        "tags": [t.lower()[:40] for k, t in plain.items() if k not in TO_TRY | FAVOURITE | _UNNAMED][:20],
    }


def _google_feature(p: dict, geometry: dict) -> dict | None:
    location = p.get("location") if isinstance(p.get("location"), dict) else {}
    old = p.get("Location") if isinstance(p.get("Location"), dict) else {}
    point = geometry.get("coordinates") if isinstance(geometry.get("coordinates"), list) else []
    return _place(
        _text(location.get("name")) or _text(p.get("Title")) or _text(old.get("Business Name")),
        address=_text(location.get("address")) or _text(old.get("Address")),
        notes=_text(p.get("Comment"), 20000),
        url=_text(p.get("google_maps_url") or p.get("Google Maps URL"), 5000),
        position=_position(point[1], point[0]) if len(point) >= 2 else {},
    )


def _mapstr_feature(p: dict, geometry: dict) -> dict | None:
    point = geometry.get("coordinates") if isinstance(geometry.get("coordinates"), list) else []
    tags = p.get("tags") if isinstance(p.get("tags"), list) else []
    place = _place(
        _text(p.get("name")), address=_text(p.get("address")), notes=_text(p.get("userComment"), 20000),
        tags=[_text(t.get("name") if isinstance(t, dict) else t, 40) for t in tags], rating=p.get("rating"),
        position=_position(point[1], point[0]) if len(point) >= 2 else {},
    )
    if place and not place["status"]:
        place["status"] = "visited"  # Mapstr is where people keep places they know
    return place


def _geojson(text: str) -> list[dict]:
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return []
    features = data.get("features") if isinstance(data, dict) else None
    out = []
    for f in features if isinstance(features, list) else []:
        if not isinstance(f, dict):
            continue
        p = f.get("properties") if isinstance(f.get("properties"), dict) else {}
        geometry = f.get("geometry") if isinstance(f.get("geometry"), dict) else {}
        google = {"google_maps_url", "Google Maps URL", "location", "Location"} & set(p)
        out.append((_google_feature if google else _mapstr_feature)(p, geometry))
    return [p for p in out if p]


def _csv(text: str, list_name: str) -> list[dict]:
    try:
        lines = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    except csv.Error:
        return []
    for at, header in enumerate(lines[:10]):  # a list's description may come first
        columns = [c.strip().lower() for c in header]
        if {"name", "usercomment"} <= set(columns):
            out = []
            for line in lines[at + 1:]:
                r = dict(zip(columns, (c.strip() for c in line), strict=False))
                place = _place(r["name"][:200], address=r.get("address", "")[:500], notes=r["usercomment"] if "usercomment" in r else "",
                               tags=[t.strip()[:40] for t in r.get("tags", "").split("#")], rating=r.get("rating"))
                if place:
                    place["status"] = place["status"] or "visited"
                    out.append(place)
            return out
        if "url" in columns and columns.index("url") >= 1:
            url = columns.index("url")
            out = []
            for line in lines[at + 1:]:
                cells = [c.strip() for c in line] + [""] * (len(columns) - len(line))
                # Only "URL" keeps its name in every language: title, note, URL, tags, comment.
                notes = [cells[1] if url > 1 else "", cells[-1] if len(columns) > url + 1 else ""]
                own_tags = cells[url + 1].split(",") if len(columns) > url + 2 else []
                out.append(_place(cells[0], notes="\n".join(n for n in notes if n), url=cells[url],
                                  tags=[list_name, *(t.strip() for t in own_tags)]))
            return [p for p in out if p]
    return []


def _files(name: str, data: bytes) -> list[tuple[str, bytes]]:
    if not data.startswith(b"PK"):
        return [(name, data)]
    out, left = [], MAX_BYTES
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                if not info.filename.lower().endswith((".json", ".geojson", ".csv")):
                    continue
                with archive.open(info) as f:  # the announced size can lie: count what comes out
                    content = f.read(left + 1)
                left -= len(content)
                if left < 0:
                    raise Unreadable
                out.append((info.filename, content))
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError) as e:
        raise Unreadable from e
    return out


def read(uploads: list[tuple[str, bytes]]) -> list[dict]:
    places: list[dict] = []
    for upload, data in uploads:
        for name, content in _files(upload, data):
            text = content.decode("utf-8-sig", "replace")
            if name.lower().endswith((".json", ".geojson")):
                places += _geojson(text)
            else:
                places += _csv(text, PurePosixPath(name).stem.strip())
    # The same place from two files (Mapstr's pair, or two Google lists) becomes one.
    merged: dict[str, dict] = {}
    for p in places:
        key = f"{names.plain(p['name'])}|{names.plain(p['address'])}"
        if not p["address"]:
            key = p["source_url"] or key
        if not (known := merged.setdefault(key, p)) or known is p:
            continue
        if known["lat"] is None:
            known["lat"], known["lon"] = p["lat"], p["lon"]
        known["rating"] = known["rating"] or p["rating"]
        known["notes"] = known["notes"] or p["notes"]
        known["favourite"] |= p["favourite"]
        known["status"] = known["status"] or p["status"]
        known["tags"] = list(dict.fromkeys([*known["tags"], *p["tags"]]))[:20]
    if len(merged) > MAX_PLACES:
        raise Unreadable
    return list(merged.values())
