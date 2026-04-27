"""
rag/clean_hotels.py

Utility for cleaning hotels.csv before embedding into ChromaDB.
NO dependencies on chroma_store (prevents circular import).
"""

import pandas as pd


def clean_hotels(path: str) -> pd.DataFrame:
    """
    Load and clean hotels dataset.

    - Standardises city names
    - Converts price and rating to numeric
    - Fills missing values safely
    """

    df = pd.read_csv(path)

    # ── Normalise columns ─────────────────────────────────────
    df["city"] = df["city"].astype(str).str.strip().str.title()

    df["price"] = (
        df["price"]
        .astype(str)
        .str.replace(",", "")
    )
    df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0)

    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0)

    df["location"] = df.get("location", "").astype(str).fillna("")

    df["name"] = df.get("name", "").astype(str).fillna("Unknown Hotel")

    return df