"""What a map link says about a place, from its address alone. Nothing is read from Google."""

import html
import re
from urllib.parse import parse_qs, unquote_plus, urlsplit

SHORT = {"maps.app.goo.gl", "goo.gl", "g.co", "share.google"}
_NUMBER = r"(-?\d{1,3}\.\d+)"


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").removeprefix("www.")
    except ValueError:
        return ""


def is_google(url: str) -> bool:
    return bool(re.fullmatch(r"(?:maps\.|consent\.)?google\.[a-z.]{2,6}", _host(url)))


def is_map(url: str) -> bool:
    host = _host(url)
    path = urlsplit(url).path if host else ""
    return (host in SHORT and (host != "goo.gl" or path.startswith("/maps"))
            or is_google(url) and (path.startswith("/maps") or host.startswith("maps."))
            or host in ("maps.apple.com", "openstreetmap.org"))


def _position(lat: str, lon: str) -> dict:
    a, b = float(lat), float(lon)
    return {"lat": a, "lon": b} if abs(a) <= 90 and abs(b) <= 180 and (a or b) else {}


def parse(url: str) -> dict:
    """Any of name, lat, lon, osm_id. Empty when the link tells nothing (a short link, say)."""
    if not (host := _host(url)):
        return {}
    parts = urlsplit(url)
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    out: dict = {}
    if host.startswith("consent.google") and "continue" in query:
        return parse(query["continue"]) if not _host(query["continue"]).startswith("consent.") else {}
    if host == "openstreetmap.org":
        if m := re.match(r"/(node|way|relation)/(\d+)", parts.path):
            out["osm_id"] = f"{m[1]}/{m[2]}"
        if m := re.search(rf"mlat={_NUMBER}&mlon={_NUMBER}", parts.query):
            out |= _position(m[1], m[2])
    elif host == "maps.apple.com":
        if m := re.fullmatch(rf"{_NUMBER},{_NUMBER}", query.get("coordinate") or query.get("ll") or ""):
            out |= _position(m[1], m[2])
        if name := query.get("name") or query.get("q"):
            out["name"] = name
    elif is_google(url):
        if m := re.search(r"/maps/(?:place|search)/([^/@]+)", parts.path):
            out["name"] = unquote_plus(m[1])
        # The pin itself when the link has it, else the centre of the map.
        if m := (re.findall(rf"!3d{_NUMBER}!4d{_NUMBER}", url) or re.findall(rf"/@{_NUMBER},{_NUMBER}", url)):
            out |= _position(*m[-1])
        if (q := query.get("q") or query.get("query")) and "name" not in out:
            if m := re.fullmatch(rf"\s*{_NUMBER}\s*,\s*{_NUMBER}\s*", q):
                out |= _position(m[1], m[2])
            else:
                out["name"] = q
        if m := re.fullmatch(rf"\s*{_NUMBER}\s*,\s*{_NUMBER}\s*", out.get("name", "")):
            out |= _position(m[1], m[2])
            del out["name"]
    if "name" in out:
        out["name"] = re.sub(r"\s+", " ", out["name"]).strip()[:200]
    return {k: v for k, v in out.items() if v != ""}


def page_title(page: str) -> str:
    """A restaurant's name from its own site: og:site_name, else the start of the title."""
    head = page[:200_000]
    m = (re.search(r"""<meta[^>]+property=["']og:site_name["'][^>]+content=["']([^"']+)""", head, re.I)
         or re.search(r"<title[^>]*>([^<]+)", head, re.I))
    name = re.split(r"\s+[|–—-]\s+", html.unescape(m[1]))[0] if m else ""
    return re.sub(r"\s+", " ", name).strip()[:200]


def site(url: str) -> str:
    """The host, when it is the restaurant's own: many share a social network's."""
    host = _host(url)
    shared = ("facebook.com", "instagram.com", "tripadvisor.fr", "tripadvisor.com", "thefork.fr", "thefork.com",
              "lafourchette.com", "linktr.ee", "google.com", "ubereats.com", "deliveroo.fr", "sites.google.com",
              "business.site", "wixsite.com")
    return "" if any(host == s or host.endswith("." + s) for s in shared) or not re.fullmatch(r"[\w.-]+", host) else host
