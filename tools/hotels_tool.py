"""
tools/hotels_tool.py

LangChain @tool wrapper around ChromaDB RAG hotel retrieval.
The agent calls this to find hotels in a city within a nightly budget.
"""

import json
from langchain.tools import tool
from rag.retriever import get_hotels


@tool
def hotels_tool(city: str, max_price_per_night: float, preference: str = "budget") -> str:
    """
    Find hotels in a city within a nightly price limit using RAG (ChromaDB).

    Args:
        city: Destination city (e.g. "Mumbai", "Delhi", "Hyderabad")
        max_price_per_night: Maximum hotel price per night in INR
        preference: Travel style — "budget", "luxury", "adventure", or "relax"

    Returns:
        JSON string with up to 5 hotels sorted by preference score,
        including name, location, price, rating.
    """
    try:
        hotels = get_hotels(city, max_price_per_night, preference)

        if not hotels:
            return json.dumps({
                "found": False,
                "city": city,
                "message": (
                    f"No hotels found in {city} under ₹{max_price_per_night}/night. "
                    f"Try increasing the accommodation budget or check city name spelling. "
                    f"Supported cities: Delhi, Mumbai, Bangalore, Chennai, Kolkata, Hyderabad."
                )
            })

        # Clean output — remove internal score field
        clean = [
            {
                "name":     h.get("name", "Unknown"),
                "city":     h.get("city", city),
                "location": h.get("location", ""),
                "price_per_night_inr": int(h.get("price", 0)),
                "rating":   round(float(h.get("rating", 0)), 1),
            }
            for h in hotels
        ]

        return json.dumps({
            "found": True,
            "city": city,
            "preference": preference,
            "hotels": clean,
            "recommended": clean[0]["name"],
        })

    except Exception as e:
        return json.dumps({"found": False, "error": str(e)})
