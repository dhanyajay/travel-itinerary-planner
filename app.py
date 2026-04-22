from fastapi import FastAPI
from pydantic import BaseModel
from rag.retriever import get_hotels, get_activities
from planner import generate_itinerary
from planner import generate_itinerary, validate_budget

app = FastAPI()

# Request schema
class TravelRequest(BaseModel):
    destination: str
    budget: int
    days: int
    preferences: dict


@app.get("/")
def home():
    return {"message": "Travel AI API running"}


@app.post("/retrieve-data")
def retrieve_data(req: TravelRequest):
    city = req.destination
    budget = req.budget
    days = req.days
    preference = req.preferences.get("type", "budget")

    # Budget split
    stay_budget = 0.4 * budget
    per_night = stay_budget / days

    # 🔥 CALL YOUR RAG
    hotels = get_hotels(city, per_night, preference)
    activities = get_activities(city, preference)

    return {
        "hotels": hotels,
        "activities": activities,
        "stay_budget": stay_budget
    }

@app.post("/plan-trip")
def plan_trip(req: TravelRequest):
    city = req.destination
    budget = req.budget
    days = req.days
    preference = req.preferences.get("type", "budget")

    stay_budget = 0.4 * budget
    per_night = stay_budget / days

    hotels = get_hotels(city, per_night, preference)
    activities = get_activities(city, preference)

    itinerary = generate_itinerary({
        "destination": city,
        "budget": budget,
        "days": days,
        "preferences": req.preferences,
        "hotels": hotels,
        "activities": activities
    })

    # 🔥 VALIDATION
    status = validate_budget(itinerary, budget)

    return {
        "itinerary": itinerary,
        "status": status,
        "hotels": hotels,
        "activities": activities
    }