"""
NextWatch Step 3: NumPy cosine-similarity recommender
=====================================================
Each movie has a 7-number genre/mood vector. Two movies are similar when their vectors
point the same way (cosine similarity close to 1.0).
"""

import json

import numpy as np
import pandas as pd


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """dot(a, b) / (|a| * |b|), returning 0.0 instead of dividing by zero."""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def recommend_movies(movies_df: pd.DataFrame, target_title: str, top_n: int = 4) -> pd.DataFrame:
    """Top `top_n` movies most similar to target_title (the target itself is excluded)."""
    matches = movies_df.index[movies_df["title"] == target_title]
    if len(matches) == 0:
        raise ValueError(f"Movie '{target_title}' not found in the pool.")
    vectors = np.array([json.loads(v) for v in movies_df["vec_json"]], dtype=float)
    target_vec = vectors[movies_df.index.get_loc(matches[0])]

    scores = np.array([cosine_similarity(target_vec, v) for v in vectors])
    result = movies_df.copy()
    result["match_pct"] = (scores * 100).round(1)
    result = result[result["title"] != target_title]
    return result.sort_values("match_pct", ascending=False).head(top_n).reset_index(drop=True)
