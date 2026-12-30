"""Addresses, through the French public service (no key, 50 requests per second).

Outside France it finds nothing, and the place is put on the map by hand.
"""

import httpx

from config import settings


async def _ask(path: str, params: dict) -> list[dict]:
    if not settings.geocoder_url:
        return []
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            answer = await client.get(f"{settings.geocoder_url}/{path}", params=params)
            answer.raise_for_status()
            return [
                {"label": f["properties"]["label"], "lat": f["geometry"]["coordinates"][1],
                 "lon": f["geometry"]["coordinates"][0], "score": f["properties"].get("score", 0)}
                for f in answer.json().get("features", [])
            ]
    except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError):
        return []  # an address is a help, never a reason to fail


async def search(text: str, limit: int = 5) -> list[dict]:
    return await _ask("search", {"q": text[:200], "limit": limit}) if len(text) >= 3 else []


async def address_at(lat: float, lon: float) -> str:
    found = await _ask("reverse", {"lat": lat, "lon": lon, "limit": 1})
    return found[0]["label"] if found else ""
