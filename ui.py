"""
ui.py — Streamlit frontend (Workflow 3).

Connects to FastAPI /plan-trip via streaming HTTP (SSE).
Shows:
  - Live agent reasoning steps as they happen
  - Budget check results (within/over budget) with colour coding
  - Streamed itinerary token-by-token as the LLM writes it
  - Final budget summary table
"""

import json
import requests
import streamlit as st

# ── Config ─────────────────────────────────────────────────────────────────────
API_URL = "http://localhost:8000/plan-trip"

CITIES = [
    "Delhi", "Mumbai", "Bangalore",
    "Chennai", "Kolkata", "Hyderabad",
]
TRAVEL_STYLES = ["budget", "luxury", "adventure", "relax"]
PACE_OPTIONS  = ["relaxed", "fast"]
CLASS_OPTIONS = ["Economy", "Business"]

# ── Page setup ──────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="✈️",
    layout="wide",
)

st.title("✈️ AI Travel Itinerary Planner")
st.caption("Powered by LangChain ReAct Agent · ChromaDB RAG · Ollama LLM · WeatherAPI")

# ── Sidebar: input form ────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Trip Details")

    origin = st.selectbox("Flying from", CITIES, index=0)
    destination = st.selectbox("Flying to", CITIES, index=1)
    email = st.text_input("Receive Itinerary via Email", placeholder="yourname@example.com")

    budget = st.number_input(
        "Total Budget (₹)", min_value=5000, max_value=500000,
        value=25000, step=1000,
    )
    days = st.number_input(
        "Number of Days", min_value=1, max_value=14,
        value=3, step=1,
    )

    col1, col2 = st.columns(2)
    with col1:
        travel_style = st.selectbox("Travel Style", TRAVEL_STYLES)
    with col2:
        pace = st.selectbox("Pace", PACE_OPTIONS)

    travel_class = st.radio("Class", CLASS_OPTIONS, horizontal=True)

    st.divider()
    plan_btn = st.button("🗺️ Plan My Trip", use_container_width=True, type="primary")

    st.divider()
    st.caption("**Supported cities (CSV data):**")
    st.caption("Delhi · Mumbai · Bangalore · Chennai · Kolkata · Hyderabad")
    st.caption("Activities fetched live from OpenTripMap for all cities.")


# ── Validation ─────────────────────────────────────────────────────────────────
if plan_btn:
    if origin == destination:
        st.error("Origin and destination must be different cities.")
        st.stop()

    payload = {
        "origin":       origin,
        "destination":  destination,
        "budget":       int(budget),
        "days":         int(days),
        "email":        email,
        "preferences":  {"type": travel_style, "pace": pace},
        "travel_class": travel_class,
    }

    # ── Layout: two columns ────────────────────────────────────────────────────
    left_col, right_col = st.columns([1, 2])

    with left_col:
        st.subheader("🤖 Agent Steps")
        steps_placeholder   = st.empty()
        budget_placeholder  = st.empty()
        steps_log: list[str] = []

    with right_col:
        st.subheader("📋 Itinerary")
        itinerary_placeholder = st.empty()
        itinerary_text = ""

    # ── Stream from FastAPI ────────────────────────────────────────────────────
    with st.spinner("Agent is planning your trip…"):
        try:
            resp = requests.post(
                API_URL,
                json=payload,
                stream=True,
                timeout=300,     # LLM can be slow — give it 5 min
            )
            resp.raise_for_status()

            for raw_line in resp.iter_lines():
                if not raw_line:
                    continue

                # SSE lines look like: b"data: {...json...}"
                line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                if not line.startswith("data: "):
                    continue

                try:
                    event = json.loads(line[6:])
                except json.JSONDecodeError:
                    continue

                etype = event.get("type", "")

                # Agent reasoning step
                if etype == "step":
                    steps_log.append(event["text"])
                    with steps_placeholder.container():
                        for s in steps_log[-12:]:   # show last 12 steps
                            st.markdown(f"<small>{s}</small>", unsafe_allow_html=True)

                # Budget validation result
                elif etype == "budget_check":
                    data = event.get("data", {})
                    within = data.get("within_budget", False)
                    total  = data.get("total_cost_inr", 0)
                    remain = data.get("remaining_inr", 0)
                    with budget_placeholder.container():
                        if within:
                            st.success(
                                f"✓ Budget OK — ₹{total:,} / ₹{int(budget):,} "
                                f"(₹{remain:,} remaining)"
                            )
                        else:
                            over = data.get("overage_inr", 0)
                            st.warning(f"⚠ Over by ₹{over:,} — agent adjusting…")
                            for s in data.get("suggestions", []):
                                st.caption(f"• {s}")

                # Streamed itinerary token
                elif etype == "token":
                    itinerary_text += event.get("text", "")
                    itinerary_placeholder.markdown(itinerary_text)

                # Error from agent or backend
                elif etype == "error":
                    st.error(f"Agent error: {event.get('text', 'Unknown error')}")
                    break

                # Stream complete
                elif etype == "done":
                    break

        except requests.exceptions.ConnectionError:
            st.error(
                "❌ Cannot connect to the FastAPI backend. "
                "Make sure it's running: `uvicorn app:app --reload`"
            )
        except requests.exceptions.Timeout:
            st.error(
                "⏱ Request timed out. The LLM may be slow — "
                "try a lighter model like `phi3` in .env if mistral-nemo is too slow."
            )
        except Exception as e:
            st.error(f"Unexpected error: {e}")

    # ── Final summary ──────────────────────────────────────────────────────────
    if itinerary_text:
        with right_col:
            st.divider()
            st.download_button(
                label="⬇️ Download Itinerary (.md)",
                data=itinerary_text,
                file_name=f"{destination.lower()}_itinerary.md",
                mime="text/markdown",
            )
        with left_col:
            st.success("✅ Planning complete!")
