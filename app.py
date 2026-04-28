import json
import asyncio
import httpx 
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv

from rag.retriever import get_hotels, get_activities
from agent import stream_itinerary

load_dotenv()

app = FastAPI(title="Travel Itinerary Planner", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request schema ──
class Preferences(BaseModel):
    type: str = "budget"
    pace: str = "relaxed"


class TravelRequest(BaseModel):
    destination:  str = Field(..., min_length=2)
    origin:       str = Field(default="Delhi", min_length=2)
    budget:       int = Field(..., gt=0)
    days:         int = Field(..., ge=1, le=30)
    preferences:  Preferences = Field(default_factory=Preferences)
    travel_class: str = Field(default="Economy")
    email:        str = Field(..., min_length=5)

    @field_validator("travel_class")
    @classmethod
    def validate_class(cls, v):
        if v not in {"Economy", "Business"}:
            raise ValueError("travel_class must be Economy or Business")
        return v

    @field_validator("destination", "origin")
    @classmethod
    def title_case(cls, v):
        return v.strip().title()


# ── SSE helper ──
def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


# ── Routes ──
@app.get("/")
def home():
    return {"message": "Travel Planner API"}


@app.post("/retrieve-data")
def retrieve_data(req: TravelRequest):
    city       = req.destination
    preference = req.preferences.type
    per_night  = (0.4 * req.budget) / max(req.days, 1)

    hotels     = get_hotels(city, per_night, preference)
    activities = get_activities(city, preference)

    return {
        "city":         city,
        "per_night_budget": round(per_night),
        "hotels":       hotels,
        "activities":   activities,
    }


@app.post("/plan-trip")
async def plan_trip(req: TravelRequest):
    if req.destination.lower() == req.origin.lower():
        raise HTTPException(400, "Origin and destination must be different cities.")

    trip = {
        "origin":       req.origin,
        "destination":  req.destination,
        "budget":       req.budget,
        "days":         req.days,
        "preference":   req.preferences.type,
        "pace":         req.preferences.pace,
        "travel_class": req.travel_class,
    }

    async def event_stream():
        final_itinerary=""
        try:
            async for event in stream_itinerary(trip):
                if event.get("type")=="token":
                    final_itinerary+=event.get("text"," ") 
                yield _sse(event)
                await asyncio.sleep(0)   
            # yield control to event loop
            if final_itinerary:
                asyncio.create_task(
                    send_to_n8n(req.email, final_itinerary, req.destination, req.budget, req.days)
                )
        except Exception as e:
            yield _sse({"type": "error", "text": str(e)})
        finally:
            yield _sse({"type": "done"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

N8N_WEBHOOK_URL = "http://127.0.0.1:5678/webhook/travel-plan"

async def send_to_n8n(email: str, itinerary: str, destination: str, budget: int = 0, days: int = 0):
    """Sends the final plan to n8n for email processing."""
    payload = {
        "email": email,
        "destination": destination,
        "itinerary": itinerary,
        "budget": budget,
        "days": days
    }
    try:
        async with httpx.AsyncClient() as client:
            await client.post(N8N_WEBHOOK_URL, json=payload, timeout=30.0)
            print(f"Successfully sent itinerary to n8n for {email}")
    except Exception as e:
        print(f"n8n notification failed: {e}")
