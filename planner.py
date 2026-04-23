import requests

def generate_itinerary(data):
    try:
        prompt = f"""
Plan a {data['days']} day trip to {data['destination']} within ₹{data['budget']}.
Preferences: {data['preferences']['type']}
Hotels: {data['hotels']}
Activities: {data['activities']}
Keep it short and clear.
"""

        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "phi3",
                "prompt": prompt,
                "stream": False
            },
            timeout=90
        )

        print("STATUS:", response.status_code)
        print("RAW:", response.text)

        if response.status_code != 200:
            return f"Ollama Error: {response.text}"

        try:
            res_json = response.json()
        except:
            return f"Invalid JSON from Ollama: {response.text}"

        return res_json.get("response", "Fallback response")

    except Exception as e:
        print("🔥 LLM ERROR:", e)
        return f"Error generating itinerary: {str(e)}"

def validate_budget(itinerary_text, budget):
    # basic check (can improve later)
    if "Total Cost" in itinerary_text:
        return "valid"
    return "check"