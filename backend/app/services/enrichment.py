import os
import urllib.parse

import httpx

from ..schemas import EnrichmentOut

# Wikimedia requires a descriptive User-Agent with contact info (see meta.wikimedia.org/wiki/User-Agent_policy).
_CONTACT = os.environ.get("WIKIPEDIA_CONTACT_URL", "https://github.com").strip()
USER_AGENT = (
    f"PMAccelerator-WeatherAssessment/1.0 (+{_CONTACT}; weather-demo/education) "
    f"Python-httpx"
)


def _wiki_headers() -> dict[str, str]:
    return {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }


def youtube_urls_for_place(query: str) -> tuple[str, str | None]:
    """Search URL always works; embed uses YouTube Data API v3 when YOUTUBE_DATA_API_KEY is set."""
    q = urllib.parse.quote_plus(f"{query} travel weather")
    search = f"https://www.youtube.com/results?search_query={q}"
    return search, None


async def _youtube_first_video_id(query: str) -> str | None:
    key = os.environ.get("YOUTUBE_DATA_API_KEY")
    if not key:
        return None
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "key": key,
        "q": f"{query} travel",
        "part": "snippet",
        "type": "video",
        "maxResults": 1,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    items = data.get("items") or []
    if not items:
        return None
    return (items[0].get("id") or {}).get("videoId")

async def _wiki_rest_summary(title: str) -> tuple[str | None, str | None] | None:
    """Fetch summary for an exact Wikipedia title; returns None if missing or blocked."""
    t = title.strip().replace(" ", "_")[:200]
    url = "https://en.wikipedia.org/api/rest/v1/page/summary/" + urllib.parse.quote(
        t, safe=""
    )
    async with httpx.AsyncClient(timeout=15.0, headers=_wiki_headers()) as client:
        r = await client.get(url)
        if r.status_code in (404, 403, 429):
            return None
        if not r.is_success:
            return None
        data = r.json()
    extract = data.get("extract")
    href = data.get("content_urls", {}).get("desktop", {}).get("page")
    return extract, href


async def _wiki_extracts_fallback(title: str) -> tuple[str | None, str | None]:
    """MediaWiki extracts API (sometimes succeeds when REST summary is blocked)."""
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "prop": "extracts",
        "exintro": 1,
        "explaintext": 1,
        "titles": title[:200],
        "format": "json",
        "redirects": 1,
    }
    async with httpx.AsyncClient(timeout=15.0, headers=_wiki_headers()) as client:
        r = await client.get(url, params=params)
        if r.status_code in (403, 429) or not r.is_success:
            return None, None
        data = r.json()
    pages = (data.get("query") or {}).get("pages") or {}
    for _pid, page in pages.items():
        extract = page.get("extract")
        if extract:
            title_res = page.get("title") or title
            wiki_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title_res.replace(' ', '_'))}"
            return extract, wiki_url
    return None, None


async def wikipedia_summary(place_name: str) -> tuple[str | None, str | None]:
    """Resolve a place name to a short Wikipedia extract (search fallback once)."""
    direct = await _wiki_rest_summary(place_name)
    if direct is not None:
        return direct
    fb = await _wiki_extracts_fallback(place_name)
    if fb[0]:
        return fb

    search_url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": place_name,
        "format": "json",
        "srlimit": 1,
    }
    async with httpx.AsyncClient(timeout=15.0, headers=_wiki_headers()) as client:
        r = await client.get(search_url, params=params)
        if r.status_code in (403, 429) or not r.is_success:
            return None, None
        data = r.json()
    hits = (data.get("query") or {}).get("search") or []
    if not hits:
        return None, None
    title = hits[0]["title"]
    second = await _wiki_rest_summary(title)
    if second is not None:
        return second
    return await _wiki_extracts_fallback(title)


def fallback_enrichment(lat: float, lon: float, label: str) -> EnrichmentOut:
    """Map + YouTube search only (if full enrichment fails)."""
    yt_search, _ = youtube_urls_for_place(label)
    osm = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=12/{lat}/{lon}"
    return EnrichmentOut(
        youtube_search_url=yt_search,
        youtube_embed_url=None,
        map_lat=lat,
        map_lon=lon,
        map_osm_url=osm,
        wikipedia_summary=None,
        wikipedia_url=None,
    )


async def build_enrichment(lat: float, lon: float, label: str) -> EnrichmentOut:
    yt_search, _ = youtube_urls_for_place(label)
    yt_embed = None
    try:
        vid = await _youtube_first_video_id(label.split(",")[0].strip())
        if vid:
            yt_embed = f"https://www.youtube.com/embed/{vid}"
    except Exception:
        pass
    osm = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=12/{lat}/{lon}"
    wiki, wiki_url = None, None
    try:
        wiki, wiki_url = await wikipedia_summary(label.split(",")[0].strip())
    except Exception:
        pass
    return EnrichmentOut(
        youtube_search_url=yt_search,
        youtube_embed_url=yt_embed,
        map_lat=lat,
        map_lon=lon,
        map_osm_url=osm,
        wikipedia_summary=wiki,
        wikipedia_url=wiki_url,
    )
