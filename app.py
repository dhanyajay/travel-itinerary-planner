from fastapi import FastAPI
from pydantic import BaseModel
from rag.retriever import get_hotels, get_activities
from planner import generate_itinerary

app = FastAPI()

# Request schema
from pydantic import BaseModel

class Preferences(BaseModel):
    type: str
    pace: str

class TravelRequest(BaseModel):
    destination: str
    budget: int
    days: int
    preferences: Preferences

@app.get("/")
def home():
    return {"message": "Travel AI API running"}


@app.post("/retrieve-data")
def retrieve_data(req: TravelRequest):
    city = req.destination
    budget = req.budget
    days = req.days
    preference = req.preferences.type if req.preferences else "budget"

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
    try:
        print("Incoming request:", req)

        city = req.destination
        budget = req.budget
        days = req.days
        preference = req.preferences.type if req.preferences else "budget"

        stay_budget = 0.4 * budget
        per_night = stay_budget / max(days, 1)

        hotels = get_hotels(city, per_night, preference)[:3] or []
        activities = get_activities(city, preference)[:5] or []

        itinerary = generate_itinerary({
            "destination": city,
            "budget": budget,
            "days": days,
            "preferences": req.preferences.dict() if req.preferences else {},
            "hotels": hotels,
            "activities": activities
        })

        return {
            "itinerary": itinerary if itinerary else "No itinerary generated",
            "status": "valid"
        }

    except Exception as e:
        import traceback
        traceback.print_exc()

        return {
            "itinerary": f"Backend error: {str(e)}",
            "status": "error"
        }
    
def validate_itinerary_math(itinerary_text, max_budget):
    # Use regex to find all ₹ or RS numbers in the text
    import re
    numbers = re.findall(r'₹\s?(\d+)', itinerary_text)
    total_detected = sum(int(n) for n in numbers)
    
    if total_detected > max_budget:
        return f"Warning: Plan exceeds budget by ₹{total_detected - max_budget}"
    return "valid"