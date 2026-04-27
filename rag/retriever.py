"""
rag/retriever.py

ChromaDB-based semantic retrieval for hotels + activities.
"""

from rag.chroma_store import get_hotel_collection, get_activity_collection


# ── HOTEL RANKING ─────────────────────────────────────────
def _rank_hotels(hotels: list[dict], preference: str) -> list[dict]:
    for h in hotels:
        price = float(h.get("price", 9999))
        rating = float(h.get("rating", 0))

        score = 1.0

        if preference == "budget":
            score += max(0, (5000 - price) / 5000)
        elif preference == "luxury":
            score += rating * 1.2
        elif preference == "adventure":
            score += rating * 0.5 + max(0, (3000 - price) / 6000)
        elif preference == "relax":
            score += rating * 0.7
        else:
            score += rating * 0.3

        h["score"] = round(score, 3)

    return sorted(hotels, key=lambda x: x["score"], reverse=True)


# ── HOTELS ────────────────────────────────────────────────
def get_hotels(city: str, max_price: float, preference: str = "budget") -> list[dict]:
    collection = get_hotel_collection()

    query = f"{preference} hotels in {city}"

    results = collection.query(
        query_texts=[query],
        n_results=min(30, collection.count()),
    )

    if not results["metadatas"] or not results["metadatas"][0]:
        return []

    hotels = []

    for meta in results["metadatas"][0]:
        if (
            meta.get("city", "").lower() == city.lower()
            and float(meta.get("price", 9999)) <= max_price
        ):
            hotels.append(dict(meta))

    ranked = _rank_hotels(hotels, preference)
    return ranked[:5]


# ── ACTIVITIES ────────────────────────────────────────────
def get_activities(city: str, preference: str) -> list[dict]:
    collection = get_activity_collection()

    query = f"{preference} activities in {city}"

    results = collection.query(
        query_texts=[query],
        n_results=min(20, collection.count()),
    )

    if not results["metadatas"] or not results["metadatas"][0]:
        return []

    activities = []

    for meta in results["metadatas"][0]:
        if meta.get("city", "").lower() == city.lower():
            item = dict(meta)

            item["score"] = (
                1.5 if preference.lower() in item.get("type", "").lower() else 1.0
            )

            activities.append(item)

    return sorted(activities, key=lambda x: x["score"], reverse=True)[:10]