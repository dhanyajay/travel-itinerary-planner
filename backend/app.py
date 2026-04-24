from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from rag.retriever import init_retrieval, get_hotels, get_activities, get_best_flights
from rag.planner import generate_itinerary

app = FastAPI()

# Requirement: Proper Backend Architecture (CORS is mandatory for React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_retrieval()

@app.get("/plan")
async def plan_trip(origin: str, destination: str, persona: str, budget: int):
    try:
        # 1. Logic is kept in the specialized files
        flights = get_best_flights(origin, destination, persona)
        hotels = get_hotels(destination, budget, preference=persona.lower())
        activities = get_activities(destination, preference="history")

        # 2. Synthesis (LLM)
        itinerary = generate_itinerary(persona, flights, hotels, activities)
        
        return {
            "status": "success",
            "itinerary": itinerary,
            "raw_data": {"flights": flights, "hotels": hotels}
        }
    except Exception as e:
        # Clean error handling for the Frontend
        raise HTTPException(status_code=500, detail=str(e))