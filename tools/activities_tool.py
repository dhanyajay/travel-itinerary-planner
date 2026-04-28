import json
import os
import httpx
from langchain.tools import tool
from rag.retriever import get_activities

OTM_BASE = "https://api.opentripmap.com/0.1/en/places"

# Map user-friendly preference → OpenTripMap 'kinds' filter
CATEGORY_MAP = {
    "adventure":  "sport,amusements,natural",
    "relax":      "spas,parks,beaches,natural",
    "culture":    "museums,historic,cultural,religion",
    "budget":     "natural,parks,historic",
    "luxury":     "spas,amusements,cultural",
}


def _fetch_opentripmap(city: str, preference: str) -> list[dict]:
    kinds = CATEGORY_MAP.get(preference.lower(), "museums,natural,amusements")
    api_key = os.getenv("OPENTRIPMAP_API_KEY", "")

    # Build params — key is optional for basic requests
    geo_params: dict = {"name": city, "country": "IN"}
    poi_params: dict = {
        "radius": 10000,
        "kinds": kinds,
        "rate": 2,      # minimum OTM quality rating (0–3)
        "format": "json",
        "limit": 12,
    }
    if api_key:
        geo_params["apikey"] = api_key
        poi_params["apikey"] = api_key

    # Step 1: geocode
    geo = httpx.get(f"{OTM_BASE}/geoname", params=geo_params, timeout=8).json()
    lat, lon = geo.get("lat"), geo.get("lon")
    if not lat or not lon:
        return []

    # Step 2: POI search
    poi_params.update({"lat": lat, "lon": lon})
    pois = httpx.get(f"{OTM_BASE}/radius", params=poi_params, timeout=8).json()

    activities = []
    for poi in pois:
        props = poi.get("properties", {})
        name = props.get("name", "").strip()
        if not name:
            continue
        kinds_str = props.get("kinds", "")
        cost = 0 if any(k in kinds_str for k in ("natural", "park")) else 300
        activities.append({
            "name":  name,
            "city":  city,
            "type":  kinds_str.split(",")[0].replace("_", " "),
            "cost":  cost,
            "note":  "Entry fee estimate — verify locally",
        })

    return activities


@tool
def activities_tool(city: str, preference: str = "budget") -> str:
    """
Fetches activities for a given city and preference.

Args:
    city (str): Destination city
    preference (str): Type of activity

Returns:
    dict: List of activities with details
"""
    # 1. Try live OpenTripMap API
    try:
        activities = _fetch_opentripmap(city, preference)
        if activities:
            return json.dumps({
                "source":     "OpenTripMap API",
                "city":       city,
                "preference": preference,
                "activities": activities,
            })
    except Exception:
        pass   # Fall through to RAG

    # 2. ChromaDB RAG fallback
    try:
        rag_results = get_activities(city, preference)
        if rag_results:
            clean = [
                {
                    "name": r.get("name", ""),
                    "city": r.get("city", city),
                    "type": r.get("type", preference),
                    "cost": int(r.get("cost", 0)),
                }
                for r in rag_results
            ]
            return json.dumps({
                "source":     "local_csv_rag",
                "city":       city,
                "preference": preference,
                "activities": clean,
            })
    except Exception:
        pass

    # 3. Generic fallback
    return json.dumps({
        "source":     "generic_fallback",
        "city":       city,
        "message":    (
            f"Could not fetch live activities for {city}. "
            f"Typical Indian city activities: heritage walk (₹0–500), "
            f"local market (₹0), museum (₹50–500), boat cruise (₹300–1000), "
            f"street food tour (₹200–500)."
        ),
    })
