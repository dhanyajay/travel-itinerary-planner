import json
import pandas as pd
from pathlib import Path
from langchain.tools import tool
from functools import lru_cache

FLIGHTS_CSV = Path(__file__).parent.parent / "data" / "flights.csv"


@lru_cache(maxsize=1)
def _load_flights() -> pd.DataFrame:
    """Load and cache the Kaggle flights CSV. Normalises city names and price."""
    df = pd.read_csv(FLIGHTS_CSV)
    df["origin"]      = df["origin"].str.strip().str.title()
    df["destination"] = df["destination"].str.strip().str.title()
    df["type"]        = df["type"].str.strip().str.title()
    df["price"]       = pd.to_numeric(
        df["price"].astype(str).str.replace(",", ""), errors="coerce"
    )
    return df.dropna(subset=["price"])


@tool
def flights_tool(origin: str, destination: str, travel_class: str = "Economy") -> str:
    """
Fetches available flight options between two cities.

Args:
    origin (str): Departure city
    destination (str): Arrival city
    travel_class (str): Class of travel

Returns:
    dict: List of flight options with price and timing
"""
    try:
        df = _load_flights()

        # Filter by route (case-insensitive)
        route_df = df[
            (df["origin"].str.lower() == origin.strip().lower()) &
            (df["destination"].str.lower() == destination.strip().lower())
        ]

        if route_df.empty:
            return json.dumps({
                "found":   False,
                "message": (
                    f"No direct flights found from {origin} to {destination} in dataset. "
                    f"Estimate ₹5,000–₹15,000 for economy. "
                    f"Covered cities: Delhi, Mumbai, Bangalore, Chennai, Kolkata, Hyderabad."
                ),
            })

        # Filter by class; fall back to all classes if no match
        class_df = route_df[route_df["type"].str.lower() == travel_class.lower()]
        if class_df.empty:
            class_df = route_df

        top = (
            class_df
            .sort_values("price")
            .head(3)[["airline", "origin", "destination", "price", "duration", "type", "departure_time"]]
            .to_dict(orient="records")
        )
        # Round prices
        for f in top:
            f["price"] = int(f["price"])

        return json.dumps({
            "found":             True,
            "route":             f"{origin} → {destination}",
            "class":             travel_class,
            "options":           top,
            "cheapest_price_inr": top[0]["price"] if top else None,
        })

    except Exception as e:
        return json.dumps({"found": False, "error": str(e)})
