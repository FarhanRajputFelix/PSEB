"""Acceptance tests for the Class 5 NextWatch Sprint. Run: pytest -v"""

import json
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from etl import RAW_DIR, run_etl
from queries import get_ranked_movies, get_unwatched_movies
from recommender import recommend_movies


def test_etl_cleans_without_silent_loss(tmp_path: Path) -> None:
    db_path = tmp_path / "test_movies.db"
    report_path = tmp_path / "quality_report.json"

    movies_raw = json.loads((RAW_DIR / "movies_raw.json").read_text(encoding="utf-8"))
    ratings_raw = pd.read_csv(RAW_DIR / "ratings_raw.csv")
    report = run_etl(movies_raw, ratings_raw, db_path=db_path, report_path=report_path)

    assert report["clean_movies"] == 15
    assert report["duplicates_removed"] == 140
    assert report["invalid_ratings_dropped"] == 54
    assert report["future_years_nulled"] == 2
    assert report["genres_normalized"] >= 5


def test_sql_having_and_left_join(tmp_path: Path) -> None:
    db_path = tmp_path / "test_movies.db"
    report_path = tmp_path / "quality_report.json"
    movies_raw = json.loads((RAW_DIR / "movies_raw.json").read_text(encoding="utf-8"))
    ratings_raw = pd.read_csv(RAW_DIR / "ratings_raw.csv")
    run_etl(movies_raw, ratings_raw, db_path=db_path, report_path=report_path)

    naive = get_ranked_movies(db_path, genre="All", min_votes=1)
    assert naive.iloc[0]["title"] == "Student Short Film"

    reliable = get_ranked_movies(db_path, genre="All", min_votes=50)
    assert reliable.iloc[0]["title"] != "Student Short Film"
    assert reliable.iloc[0]["vote_count"] >= 50

    unwatched = get_unwatched_movies(db_path)
    assert len(unwatched) == 2


def test_cosine_recommender(tmp_path: Path) -> None:
    db_path = tmp_path / "test_movies.db"
    report_path = tmp_path / "quality_report.json"
    movies_raw = json.loads((RAW_DIR / "movies_raw.json").read_text(encoding="utf-8"))
    ratings_raw = pd.read_csv(RAW_DIR / "ratings_raw.csv")
    run_etl(movies_raw, ratings_raw, db_path=db_path, report_path=report_path)

    pool = get_ranked_movies(db_path, genre="All", min_votes=20)
    recs = recommend_movies(pool, "Interstellar", top_n=4)
    assert len(recs) == 4
    assert "Interstellar" not in recs["title"].tolist()
    assert recs.iloc[0]["match_pct"] >= 85.0
