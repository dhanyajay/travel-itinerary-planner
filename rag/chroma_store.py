"""
rag/chroma_store.py

ChromaDB persistent vector store for hotels + activities.
"""

import os
import pandas as pd
import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

load_dotenv()

# ── Config ────────────────────────────────────────────────
PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

HOTELS_CSV = os.path.join(DATA_DIR, "hotels.csv")
ACTIVITIES_CSV = os.path.join(DATA_DIR, "activities.csv")

EMBED_MODEL = "all-MiniLM-L6-v2"

# ── Singleton ─────────────────────────────────────────────
_client = None
_hotel_col = None
_activity_col = None


def _get_client():
    global _client
    if _client is None:
        os.makedirs(PERSIST_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=PERSIST_DIR)
    return _client


def _embed_fn():
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBED_MODEL
    )


# ── INGEST HOTELS ─────────────────────────────────────────
def _ingest_hotels(collection):
    from rag.clean_hotels import clean_hotels   # ✅ LAZY IMPORT (fix)

    df = clean_hotels(HOTELS_CSV)

    df["text"] = df.apply(
        lambda r: (
            f"{r['name']} in {r['city']} "
            f"located at {r['location']} "
            f"price {r['price']} rating {r['rating']}"
        ),
        axis=1,
    )

    ids = [f"hotel_{i}" for i in range(len(df))]
    documents = df["text"].tolist()
    metadatas = df[["name", "city", "price", "rating", "location"]].to_dict("records")

    for m in metadatas:
        m["price"] = float(m.get("price", 0))
        m["rating"] = float(m.get("rating", 0))
        m["location"] = str(m.get("location", ""))

    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    print(f"[ChromaDB] Ingested {len(df)} hotels.")


# ── INGEST ACTIVITIES ─────────────────────────────────────
def _ingest_activities(collection):
    df = pd.read_csv(ACTIVITIES_CSV)

    df["city"] = df["city"].astype(str).str.strip().str.title()

    df["text"] = df.apply(
        lambda r: f"{r['name']} in {r['city']} type {r['type']} cost {r['cost']}",
        axis=1,
    )

    ids = [f"activity_{i}" for i in range(len(df))]
    documents = df["text"].tolist()
    metadatas = df[["name", "city", "type", "cost"]].to_dict("records")

    for m in metadatas:
        m["cost"] = float(m.get("cost", 0))

    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    print(f"[ChromaDB] Ingested {len(df)} activities.")


# ── PUBLIC ACCESS ─────────────────────────────────────────
def get_hotel_collection():
    global _hotel_col
    if _hotel_col is not None:
        return _hotel_col

    client = _get_client()

    _hotel_col = client.get_or_create_collection(
        name="hotels",
        embedding_function=_embed_fn(),
        metadata={"hnsw:space": "cosine"},
    )

    if _hotel_col.count() == 0:
        print("[ChromaDB] Ingesting hotels...")
        _ingest_hotels(_hotel_col)

    return _hotel_col


def get_activity_collection():
    global _activity_col
    if _activity_col is not None:
        return _activity_col

    client = _get_client()

    _activity_col = client.get_or_create_collection(
        name="activities",
        embedding_function=_embed_fn(),
        metadata={"hnsw:space": "cosine"},
    )

    if _activity_col.count() == 0:
        print("[ChromaDB] Ingesting activities...")
        _ingest_activities(_activity_col)

    return _activity_col


def reset_collections():
    client = _get_client()

    for name in ["hotels", "activities"]:
        try:
            client.delete_collection(name)
            print(f"Dropped {name}")
        except:
            pass

    global _hotel_col, _activity_col
    _hotel_col = _activity_col = None

    get_hotel_collection()
    get_activity_collection()

    print("Rebuilt Chroma collections.")