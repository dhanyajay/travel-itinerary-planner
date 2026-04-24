from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

def generate_itinerary(data):
    try:
        # Initialize the Local LLM
        llm = Ollama(model="phi3", base_url="http://localhost:11434", timeout=120)

        template = """
You are a travel assistant. Create a {days}-day plan for {destination} (Budget: ₹{budget}).
Use ONLY these items:
Hotels: {hotels}
Activities: {activities}

Format:
Day X: Morning, Afternoon, Evening. 
Keep descriptions to 10 words per activity.
"""

        prompt = PromptTemplate.from_template(template)

        # Create the chain
        chain = prompt | llm | StrOutputParser()

        # Run the chain
        itinerary = chain.invoke({
            "days": data['days'],
            "destination": data['destination'],
            "budget": data['budget'],
            "pref": data['preferences'].get('type', 'budget'),
            "hotels": data['hotels'],
            "activities": data['activities']
        })

        return itinerary

    except Exception as e:
        print(f"🔥 LangChain Error: {e}")
        return f"Error: {str(e)}"
