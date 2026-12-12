"""Data loading, cleaning and similarity engine for the Smart Phone Finder.

No Streamlit code lives here, so everything in this file can be tested with pytest.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
PHONES_CSV = DATA_DIR / "phones_raw.csv"
BRANDS_JSON = DATA_DIR / "brands.json"

PKR_PER_USD = 280  # rate used by the lab
FEATURE_COLS = ["price_pkr", "ram_gb", "storage_gb", "battery_mah", "camera_mp"]
REQUIRED_COLS = ["model", "brand", *FEATURE_COLS]


def load_raw(source=PHONES_CSV) -> pd.DataFrame:
    """Read the phones CSV exactly as it is (path or uploaded file). No cleaning yet."""
    return pd.read_csv(source)


def load_brands(path: Path = BRANDS_JSON) -> pd.DataFrame:
    """Read brands.json (country + official PTA warranty) into a DataFrame."""
    with open(path, encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


def missing_required_columns(df: pd.DataFrame) -> list[str]:
    """Return the required columns that an uploaded CSV does not have."""
    return [c for c in REQUIRED_COLS if c not in df.columns]


def clean_phones(raw: pd.DataFrame, brands: pd.DataFrame | None = None) -> pd.DataFrame:
    """Return a cleaned copy: stripped text, price in USD, and brand info merged in."""
    df = raw.copy()
    df["model"] = df["model"].astype(str).str.strip()
    df["brand"] = df["brand"].astype(str).str.strip()  # fixes " Samsung "
    df["price_usd"] = (df["price_pkr"] / PKR_PER_USD).round(0).astype(int)

    if brands is not None:
        df = df.merge(brands, on="brand", how="left")  # left join keeps every phone
        df["official_pta_warranty"] = df["official_pta_warranty"].map(
            {True: "Yes", False: "No"}
        ).fillna("Unknown")
        df["country"] = df["country"].fillna("Unknown")
    return df.reset_index(drop=True)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Similarity of two vectors on a 0.0 to 1.0 scale (1.0 = same direction)."""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def normalize_matrix(matrix: np.ndarray) -> np.ndarray:
    """Scale every column to 0..1 so big numbers (price) don't drown out small ones (RAM)."""
    col_min = matrix.min(axis=0)
    span = matrix.max(axis=0) - col_min
    span = np.where(span == 0, 1.0, span)  # avoid dividing by zero for constant columns
    return (matrix - col_min) / span


def find_similar_phones(df: pd.DataFrame, target_model: str) -> pd.DataFrame:
    """Every other phone, ranked by cosine similarity to target_model (match_pct 0..100)."""
    df = df.reset_index(drop=True)
    hits = df.index[df["model"].str.lower() == target_model.strip().lower()]
    if len(hits) == 0:
        raise ValueError(f"Phone '{target_model}' not found.")
    target_idx = hits[0]

    matrix = normalize_matrix(df[FEATURE_COLS].to_numpy(dtype=np.float64))
    target_vec = matrix[target_idx]
    scores = np.array([cosine_similarity(target_vec, row) for row in matrix])

    result = df.copy()
    result["match_pct"] = (scores * 100).round(1)
    result = result.drop(index=target_idx)  # a phone is not "similar" to itself
    return result.sort_values("match_pct", ascending=False).reset_index(drop=True)


def apply_filters(
    similar: pd.DataFrame,
    max_budget_pkr: int = 0,
    brands: list[str] | None = None,
    min_ram_gb: int = 0,
) -> pd.DataFrame:
    """Keep only alternatives that satisfy the user's filters (budget 0 = any)."""
    out = similar
    if max_budget_pkr and max_budget_pkr > 0:
        out = out[out["price_pkr"] <= max_budget_pkr]
    if brands:
        out = out[out["brand"].isin(brands)]
    if min_ram_gb:
        out = out[out["ram_gb"] >= min_ram_gb]
    return out.reset_index(drop=True)
