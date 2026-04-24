import pandas as pd
import os
from sentence_transformers import SentenceTransformer
from .vector_store import VectorStore

# Initialize Model and Store
model = SentenceTransformer('all-MiniLM-L6-v2')
hotel_store = VectorStore(dim=384)

HOTEL_INDEX = "data/hotel_index.faiss"
HOTEL_META = "data/hotel_meta.pkl"

def init_retrieval():
    if os.path.exists(HOTEL_INDEX):
        hotel_store.load(HOTEL_INDEX, HOTEL_META)
    else:
        # Create directory if not exists
        os.makedirs("data", exist_ok=True)
        df = pd.read_csv("data/hotels.csv")
        # Cleaning/formatting for embedding
        df['text'] = df['Hotel Name'] + " in " + df['City'] + " Rating: " + df['Rating'].astype(str)
        embeddings = model.encode(df['text'].tolist())
        hotel_store.add(embeddings, df.to_dict('records'))
        hotel_store.save(HOTEL_INDEX, HOTEL_META)

def get_best_flights(origin, dest, persona):
    df = pd.read_csv("data/flights.csv")
    route = df[(df['origin'].str.lower() == origin.lower()) & 
               (df['destination'].str.lower() == dest.lower())]
    
    if persona == "Luxury":
        return route.sort_values('price', ascending=False).head(2).to_dict('records')
    return route.sort_values('price').head(2).to_dict('records')

def get_activities(city):
    df = pd.read_csv("data/activities.csv")
    return df[df['city'].str.lower() == city.lower()].to_dict('records')