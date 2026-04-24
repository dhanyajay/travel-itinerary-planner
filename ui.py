import streamlit as st
import requests

st.title("🌍 AI Travel Planner")

# Inputs
destination = st.text_input("Destination", "Hyderabad")
budget = st.number_input("Budget (₹)", value=20000)
days = st.number_input("Days", value=3)
travel_type = st.selectbox(
    "Travel Type",
    ["budget", "luxury", "adventure", "relax"]
)

pace = st.selectbox(
    "Travel Pace",
    ["relaxed", "fast"]
)

if st.button("Generate Plan"):

    payload = {
        "destination": destination,
        "budget": budget,
        "days": days,
        "preferences": {
            "type": travel_type,
            "pace": pace
        }
    }

    with st.spinner("Planning your trip..."):
        response = requests.post(
            "http://localhost:5678/webhook-test/travel-plan",
            json=payload
        )

    #result = response.json()
    print("RAW RESPONSE:", response.text)

    try:
        result = response.json()
        if isinstance(result, list) and len(result) > 0:
            data = result[0]
        else:
            data = result
    except:
        st.error("Invalid response from server")
        st.text(response.text)
        st.stop()

    st.subheader("🧾 Itinerary")
    itinerary_text = data.get("itinerary", "No itinerary generated")
    st.markdown(itinerary_text)

    st.subheader("📊 Status")
    st.write(data.get("status"))