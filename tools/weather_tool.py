"""
tools/weather_tool.py

LangChain @tool for current weather and 3-day forecast.
Uses WeatherAPI.com free tier (1M calls/month, no credit card).
Degrades gracefully if WEATHER_API_KEY is not set.
"""

import json
import os
import httpx
from langchain.tools import tool

WEATHER_BASE = "http://api.weatherapi.com/v1"


def _packing_advice(avg_temp_c: float, will_rain: bool) -> str:
    """Return simple packing advice based on temperature and rain probability."""
    tips = []
    if avg_temp_c >= 32:
        tips.append("light cotton clothes, sunscreen, cap, sunglasses")
    elif avg_temp_c >= 24:
        tips.append("light clothes, a thin layer for evenings")
    elif avg_temp_c >= 16:
        tips.append("light layers, a medium jacket")
    else:
        tips.append("warm jacket, thermals")
    if will_rain:
        tips.append("umbrella or compact rain jacket")
    return ", ".join(tips)


@tool
def weather_tool(city: str) -> str:
    """
    Get current weather and 3-day forecast for a city in India.
    Also returns packing advice based on the forecast.

    Args:
        city: City name (e.g. "Mumbai", "Delhi", "Hyderabad")

    Returns:
        JSON with current conditions, 3-day forecast, and packing tips.
        Falls back gracefully if the API key is not configured.
    """
    api_key = os.getenv("WEATHER_API_KEY", "").strip()

    # Graceful degradation — planner can still work without weather
    if not api_key or api_key == "your_weatherapi_key_here":
        return json.dumps({
            "available":      False,
            "city":           city,
            "packing_advice": "Light cotton clothes and an umbrella (safe default for Indian cities).",
            "message":        "Weather API key not configured. Add WEATHER_API_KEY to .env for live forecasts.",
        })

    try:
        resp = httpx.get(
            f"{WEATHER_BASE}/forecast.json",
            params={
                "key":    api_key,
                "q":      city,
                "days":   3,
                "aqi":    "no",
                "alerts": "no",
            },
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()

        current = data["current"]
        forecast_days = data["forecast"]["forecastday"]

        # Summarise each forecast day
        summary = []
        total_temp = 0.0
        will_rain  = False
        for day in forecast_days:
            d = day["day"]
            total_temp += d["avgtemp_c"]
            if d["daily_will_it_rain"]:
                will_rain = True
            summary.append({
                "date":       day["date"],
                "max_c":      d["maxtemp_c"],
                "min_c":      d["mintemp_c"],
                "avg_c":      d["avgtemp_c"],
                "condition":  d["condition"]["text"],
                "rain_pct":   d["daily_chance_of_rain"],
            })

        avg_temp = round(total_temp / len(forecast_days), 1)

        return json.dumps({
            "available": True,
            "city":      city,
            "current": {
                "temp_c":       current["temp_c"],
                "feels_like_c": current["feelslike_c"],
                "condition":    current["condition"]["text"],
                "humidity_pct": current["humidity"],
                "wind_kph":     current["wind_kph"],
            },
            "forecast_3_days": summary,
            "avg_temp_c":      avg_temp,
            "expect_rain":     will_rain,
            "packing_advice":  _packing_advice(avg_temp, will_rain),
        })

    except httpx.HTTPStatusError as e:
        return json.dumps({
            "available": False,
            "city":      city,
            "message":   f"WeatherAPI HTTP error {e.response.status_code}. Check your API key.",
            "packing_advice": "Light cotton clothes and an umbrella.",
        })
    except Exception as e:
        return json.dumps({
            "available": False,
            "city":      city,
            "message":   f"Weather fetch failed: {str(e)}",
            "packing_advice": "Light cotton clothes and an umbrella.",
        })
