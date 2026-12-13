"""
NextWatch Step 1: ETL pipeline
==============================
run_etl() cleans the raw movie + rating files and loads them into SQLite:
1. Normalizes messy genre strings (" sci-fi ", "SciFi", "ACTION" -> canonical Title Case).
2. Keeps movies with impossible future years (> 2026) but sets release_year to NULL (zero silent loss).
3. Deduplicates ratings on (user_id, movie_id), keeping the latest rated_at.
4. Drops ratings outside [1.0, 5.0] and logs the exact count.
5. Loads clean `movies` and `ratings` tables into SQLite and writes quality_report.json.
data/raw/ is only ever read, never written. Re-running gives identical outputs (tables are replaced).
"""

import json
import sqlite3
from pathlib import Path
from typing import Callable

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
DEFAULT_DB_PATH = CLEAN_DIR / "movies.db"
DEFAULT_REPORT_PATH = CLEAN_DIR / "quality_report.json"

MAX_VALID_YEAR = 2026
MIN_RATING, MAX_RATING = 1.0, 5.0

GENRE_MAP = {
    "sci-fi": "Sci-Fi",
    "scifi": "Sci-Fi",
    "action": "Action",
    "drama": "Drama",
    "thriller": "Thriller",
    "comedy": "Comedy",
}


def _say(on_step: Callable[[str], None] | None, message: str) -> None:
    if on_step:
        on_step(message)


def clean_movies(movies_raw: list[dict]) -> tuple[pd.DataFrame, dict]:
    """Normalize genres and null impossible years. Never drops a movie."""
    movies = pd.DataFrame(movies_raw)
    original_genre = movies["genre"].astype(str)
    movies["genre"] = original_genre.str.strip().str.lower().map(GENRE_MAP).fillna(
        original_genre.str.strip().str.title()
    )
    genres_normalized = int((movies["genre"] != original_genre).sum())

    year = pd.to_numeric(movies["release_year"], errors="coerce")
    future = year > MAX_VALID_YEAR
    movies["release_year"] = year.mask(future).astype("Int64")  # keep the movie, null the year
    movies["vec_json"] = movies["vec"].apply(json.dumps)
    movies = movies.drop(columns=["vec"])
    return movies, {"genres_normalized": genres_normalized, "future_years_nulled": int(future.sum())}


def clean_ratings(ratings_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Deduplicate on (user_id, movie_id) keeping the latest vote, then drop out-of-range ratings."""
    ratings = ratings_df.copy()
    ratings["rating"] = pd.to_numeric(ratings["rating"], errors="coerce")
    ratings["rated_at"] = pd.to_datetime(ratings["rated_at"], errors="coerce")

    ratings = ratings.sort_values("rated_at", kind="stable")
    deduped = ratings.drop_duplicates(subset=["user_id", "movie_id"], keep="last")
    duplicates_removed = len(ratings) - len(deduped)

    valid = deduped["rating"].between(MIN_RATING, MAX_RATING)  # NaN counts as invalid
    invalid_dropped = int((~valid).sum())
    clean = deduped[valid].sort_values(["user_id", "movie_id"]).reset_index(drop=True)
    clean["rated_at"] = clean["rated_at"].dt.strftime("%Y-%m-%d")
    return clean, {"duplicates_removed": duplicates_removed, "invalid_ratings_dropped": invalid_dropped}


def run_etl(
    movies_raw: list[dict],
    ratings_df: pd.DataFrame,
    db_path: Path = DEFAULT_DB_PATH,
    report_path: Path = DEFAULT_REPORT_PATH,
    on_step: Callable[[str], None] | None = None,
) -> dict:
    """Run the full pipeline and return the quality report (also saved as JSON)."""
    db_path, report_path = Path(db_path), Path(report_path)

    _say(on_step, "EXTRACT: raw files loaded (data/raw/ stays untouched)")
    movies, movie_stats = clean_movies(movies_raw)
    _say(on_step, f"TRANSFORM movies: {movie_stats['genres_normalized']} genre labels standardized, "
                  f"{movie_stats['future_years_nulled']} future year(s) set to NULL (movies kept)")

    ratings, rating_stats = clean_ratings(ratings_df)
    _say(on_step, f"TRANSFORM ratings: {rating_stats['duplicates_removed']} duplicate votes removed "
                  f"(latest kept), {rating_stats['invalid_ratings_dropped']} out-of-range ratings dropped")

    unknown = int((~ratings["movie_id"].isin(movies["movie_id"])).sum())
    report = {
        "raw_movies": len(movies_raw),
        "clean_movies": len(movies),
        "raw_ratings": len(ratings_df),
        "clean_ratings": len(ratings),
        "ratings_for_unknown_movies": unknown,
        **movie_stats,
        **rating_stats,
    }
    report["rows_accounted_for"] = (
        report["clean_ratings"] + report["duplicates_removed"] + report["invalid_ratings_dropped"]
        == report["raw_ratings"]
    )

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        movies.to_sql("movies", conn, if_exists="replace", index=False)
        ratings.to_sql("ratings", conn, if_exists="replace", index=False)
    ratings.to_csv(report_path.parent / "ratings_cleaned.csv", index=False)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    _say(on_step, f"LOAD: movies.db written ({len(movies)} movies, {len(ratings):,} ratings) + quality_report.json")
    return report
