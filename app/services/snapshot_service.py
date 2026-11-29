"""
Lightweight Public Data Sample & Visual Snapshot Service (Render Free Tier Safe)
Uses sanctioned public JSON APIs (US Govt NPPES NPI Registry, OpenStreetMap) and HTTP screenshot
endpoints with zero headless browsers (< 5 MB RAM footprint).
"""
import logging
import re
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger("condigence.services.snapshot")

US_STATE_MAP = {
    "washington dc": ("Washington", "DC"),
    "washington, dc": ("Washington", "DC"),
    "washington d.c.": ("Washington", "DC"),
    "dc": ("Washington", "DC"),
    "new york": ("New York", "NY"),
    "austin": ("Austin", "TX"),
    "chicago": ("Chicago", "IL"),
    "san francisco": ("San Francisco", "CA"),
    "los angeles": ("Los Angeles", "CA"),
    "miami": ("Miami", "FL"),
    "seattle": ("Seattle", "WA"),
    "boston": ("Boston", "MA"),
}


def _extract_location(goal_lower: str) -> tuple[str, str]:
    for key, (city, state) in US_STATE_MAP.items():
        if key in goal_lower:
            return city, state
    # Fallback regex for "in <City>"
    m = re.search(r"\bin\s+([A-Za-z\s]{3,25})(?:,|\s+usa|\s+us|$)", goal_lower, re.IGNORECASE)
    if m:
        raw_city = m.group(1).strip().title()
        return raw_city, ""
    return "Washington", "DC"


def is_data_collection_goal(goal: str) -> bool:
    g = goal.lower()
    return any(k in g for k in [
        "collect", "dentist", "doctors", "clinic", "leads", "directory",
        "dataset", "find all", "list of", "scrape", "extract", "data in"
    ])


async def fetch_public_directory_sample(goal: str, limit: int = 15) -> Dict[str, Any]:
    """
    Fetches real verified sample records from sanctioned public APIs for directory/lead-gen
    prompts (e.g., 'collect all dentists in Washington DC, USA') without any browser scraping.
    """
    g_lower = goal.lower()
    if not is_data_collection_goal(goal):
        return {}

    city, state = _extract_location(g_lower)

    # 1. Official US Government NPPES NPI Registry API (Free, Legal, Auth-free for US medical/dental)
    is_medical = any(w in g_lower for w in ["dentist", "dental", "doctor", "physician", "clinic", "medical", "therapist", "hospital", "pharmacy"])
    if is_medical:
        taxonomy = "Dentist" if "dentist" in g_lower or "dental" in g_lower else "Clinic"
        params: Dict[str, Any] = {
            "version": "2.1",
            "taxonomy_description": taxonomy,
            "city": city,
            "limit": min(limit, 25),
        }
        if state:
            params["state"] = state

        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get("https://npiregistry.cms.hhs.gov/api/", params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    results = data.get("results", [])
                    records: List[Dict[str, str]] = []
                    for r in results:
                        basic = r.get("basic", {})
                        name = (
                            basic.get("organization_name")
                            or f"{basic.get('first_name', '')} {basic.get('last_name', '')}".strip()
                            or "Verified Practitioner"
                        )
                        if basic.get("credential"):
                            name = f"{name}, {basic.get('credential')}"
                        addrs = r.get("addresses", [])
                        loc = addrs[0] if addrs else {}
                        addr_str = f"{loc.get('address_1', '')}, {loc.get('city', city)} {loc.get('state', state)} {loc.get('postal_code', '')[:5]}".strip(", ")
                        phone = loc.get("telephone_number", "N/A")
                        taxs = r.get("taxonomies", [])
                        spec = taxs[0].get("desc", taxonomy) if taxs else taxonomy
                        records.append({
                            "name": name,
                            "category": spec,
                            "npi_id": str(r.get("number", "")),
                            "address": addr_str,
                            "phone": phone,
                            "city": loc.get("city", city),
                            "state": loc.get("state", state),
                        })
                    if records:
                        logger.info(f"Fetched {len(records)} live verified records from NPPES NPI Registry ({city}, {state})")
                        return {
                            "source_api": "US Govt NPPES NPI Registry (npiregistry.cms.hhs.gov)",
                            "query": f"{taxonomy} in {city}, {state}".strip(", "),
                            "total_returned": len(records),
                            "sample_records": records,
                        }
        except Exception as e:
            logger.warning(f"NPPES API sample fetch skipped/failed: {e}")

    # 2. General OpenStreetMap Nominatim lookup for public places/organizations
    try:
        search_q = goal
        if len(search_q) > 80:
            search_q = f"businesses in {city} {state}".strip()
        async with httpx.AsyncClient(timeout=7.0, headers={"User-Agent": "CondigenceOps/1.0"}) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": search_q, "format": "json", "addressdetails": 1, "limit": min(limit, 10)},
            )
            if resp.status_code == 200:
                items = resp.json()
                records = [
                    {
                        "name": it.get("display_name", "").split(",")[0],
                        "category": it.get("type", "place").title(),
                        "npi_id": str(it.get("osm_id", "")),
                        "address": it.get("display_name", ""),
                        "phone": "Available via Google Places API (P0 Phase)",
                        "city": city,
                        "state": state or "Global",
                    }
                    for it in items
                ]
                if records:
                    return {
                        "source_api": "OpenStreetMap Nominatim Public Directory",
                        "query": search_q,
                        "total_returned": len(records),
                        "sample_records": records,
                    }
    except Exception as e:
        logger.warning(f"OSM Nominatim fallback skipped: {e}")

    return {}


async def fetch_url_screenshot_bytes(target_url: str) -> Optional[bytes]:
    """
    Fetches a PNG visual snapshot of a public webpage using Microlink HTTP API
    (0 MB headless browser RAM overhead on Render Free Tier).
    """
    if not target_url.startswith(("http://", "https://")):
        return None
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            meta = await client.get(
                "https://api.microlink.io/",
                params={"url": target_url, "screenshot": "true", "meta": "false"},
            )
            if meta.status_code == 200:
                shot_url = meta.json().get("data", {}).get("screenshot", {}).get("url")
                if shot_url:
                    img_resp = await client.get(shot_url)
                    if img_resp.status_code == 200:
                        return img_resp.content
    except Exception as e:
        logger.warning(f"Remote screenshot fetch failed for {target_url}: {e}")
    return None
