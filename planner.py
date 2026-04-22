from openai import OpenAI

client = OpenAI()

def generate_itinerary(data):
    prompt = f"""
You are an AI travel planner.

Destination: {data['destination']}
Days: {data['days']}
Budget: {data['budget']}

User Preferences:
{data['preferences']}

Available Hotels:
{data['hotels']}

Available Activities:
{data['activities']}

Constraints:
- Stay within total budget
- Match user preferences
- Maintain pace

Create a day-by-day itinerary.

Format:

Day 1:
- Stay:
- Activities:
- Cost:

Also provide total cost.
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content

def validate_budget(itinerary_text, budget):
    # basic check (can improve later)
    if "Total Cost" in itinerary_text:
        return "valid"
    return "check"