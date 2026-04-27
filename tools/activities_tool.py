"""
tools/activities_tool.py

LangChain @tool for fetching tourist activities.

Priority order:
  1. OpenTripMap API (free, global coverage, no key needed for basic use)
  2. ChromaDB RAG from activities.csv (fallback — only covers Goa currently)
  3. Generic hardcoded suggestions (last resort)
"""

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
    """
    Two-step OTM query:
      1. Geocode city name → lat/lon
      2. Search POIs near that point filtered by category kind
    Returns a list of activity dicts or empty list on failure.
    """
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
    Find tourist activities and attractions in a city.

    Args:
        city: Destination city (e.g. "Mumbai", "Goa", "Delhi")
        preference: Travel type — "budget", "luxury", "adventure", "relax", "culture"

    Returns:
        JSON with a list of activities including name, type, and estimated cost in INR.
        Sources: OpenTripMap API (primary) or CSV/RAG (fallback).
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

    # 2. ChromaDB RAG fallback (covers Goa well)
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
