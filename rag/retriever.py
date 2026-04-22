import pandas as pd
from rag.embed import get_embedding
from rag.vector_store import VectorStore
from rag.clean_hotels import clean_hotels

# Load data
hotels_df = clean_hotels("data/hotels.csv")
activities_df = pd.read_csv("data/activities.csv")

# Create text for embedding
hotels_df["text"] = hotels_df.apply(
    lambda x: f"{x['name']} in {x['city']} located at {x['location']} price {x['price']} rating {x['rating']}",
    axis=1
)


activities_df["text"] = activities_df.apply(
    lambda x: f"{x['name']} in {x['city']} type {x['type']} cost {x['cost']}",
    axis=1
)

# Generate embeddings
hotel_embeddings = get_embedding(hotels_df["text"].tolist())
activity_embeddings = get_embedding(activities_df["text"].tolist())

# Create vector stores
hotel_store = VectorStore(dim=hotel_embeddings.shape[1])
activity_store = VectorStore(dim=activity_embeddings.shape[1])

# Add data
hotel_store.add(hotel_embeddings, hotels_df.to_dict("records"))
activity_store.add(activity_embeddings, activities_df.to_dict("records"))


def get_activities(city, preference):
    query = f"{preference} activities in {city}"
    query_embedding = get_embedding([query])[0]

    results = activity_store.search(query_embedding, k=10)

    # Filter + personalize
    for r in results:
        r["score"] = 1
        if r["type"] == preference:
            r["score"] += 0.5

    filtered = [
        r for r in results
        if r["city"].lower() == city.lower()
    ]

    return sorted(filtered, key=lambda x: x["score"], reverse=True)

def rank_hotels(hotels, preference):
    for h in hotels:
        h["score"] = 1

        # Budget preference
        if preference == "budget":
            h["score"] += (1 / (h["price"] + 1))

        # Luxury preference
        if preference == "luxury":
            h["score"] += h["rating"]

    return sorted(hotels, key=lambda x: x["score"], reverse=True)

def get_hotels(city, max_price, preference="budget"):
    query = f"hotels in {city}"
    query_embedding = get_embedding([query])[0]

    results = hotel_store.search(query_embedding, k=20)

    filtered = [
        h for h in results
        if h["city"].lower() == city.lower()
        and h["price"] <= max_price
    ]

    ranked = rank_hotels(filtered, preference)

    return ranked[:5]