import httpx

from ..schemas import GeocodeResult

USER_AGENT = (
    "PMAccelerator-WeatherAssessment/1.0 (+https://github.com; nominatim) Python-httpx"
)


async def search_location(query: str) -> GeocodeResult | None:
    """Resolve a place name / zip / landmark via Open-Meteo geocoding (fuzzy search)."""
    q = query.strip()
    if not q:
        return None
    url = "https://geocoding-api.open-meteo.com/v1/search"
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, params={"name": q, "count": 10, "language": "en"})
        r.raise_for_status()
        data = r.json()
    results = data.get("results") or []
    if not results:
        return None
    best = results[0]
    name = best.get("name") or q
    admin = best.get("admin1")
    country = best.get("country") or ""
    label = ", ".join(p for p in [name, admin, country] if p)
    return GeocodeResult(
        name=label,
        latitude=float(best["latitude"]),
        longitude=float(best["longitude"]),
        country_code=best.get("country_code"),
        admin1=admin,
    )


async def reverse_geocode(lat: float, lon: float) -> GeocodeResult | None:
    """Resolve coordinates to a label via Nominatim (OSM)."""
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        "lat": lat,
        "lon": lon,
        "format": "json",
        "addressdetails": 1,
    }
    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(timeout=20.0, headers=headers) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    addr = data.get("address") or {}
    parts = [
        addr.get("city")
        or addr.get("town")
        or addr.get("village")
        or addr.get("hamlet"),
        addr.get("state"),
        addr.get("country"),
    ]
    label = ", ".join(str(p) for p in parts if p) or data.get("display_name", "")
    return GeocodeResult(
        name=label or f"{lat:.4f}, {lon:.4f}",
        latitude=lat,
        longitude=lon,
        country_code=(addr.get("country_code") or "").upper() or None,
        admin1=addr.get("state"),
    )
