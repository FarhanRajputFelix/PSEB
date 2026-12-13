"""
NextWatch Step 2: parameterized SQLite queries
==============================================
All user input goes in through ? placeholders (never string formatting).
"""

import sqlite3
from pathlib import Path

import pandas as pd


def get_ranked_movies(db_path: Path, genre: str = "All", min_votes: int = 50) -> pd.DataFrame:
    """INNER JOIN + GROUP BY + HAVING COUNT >= ?. Best average first, ties broken by more votes."""
    sql = """
        SELECT m.movie_id, m.title, m.genre, m.release_year, m.vec_json,
               ROUND(AVG(r.rating), 2) AS avg_rating,
               COUNT(r.rating)         AS vote_count
        FROM movies m
        INNER JOIN ratings r ON m.movie_id = r.movie_id
        WHERE (? = 'All' OR m.genre = ?)
        GROUP BY m.movie_id, m.title, m.genre, m.release_year, m.vec_json
        HAVING COUNT(r.rating) >= ?
        ORDER BY avg_rating DESC, vote_count DESC;
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=(genre, genre, int(min_votes)))


def get_unwatched_movies(db_path: Path) -> pd.DataFrame:
    """LEFT JOIN keeps every movie; WHERE r.rating IS NULL keeps only those nobody rated."""
    sql = """
        SELECT m.movie_id, m.title, m.genre, m.release_year
        FROM movies m
        LEFT JOIN ratings r ON m.movie_id = r.movie_id
        WHERE r.rating IS NULL
        ORDER BY m.title;
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def get_year_trend(db_path: Path) -> pd.DataFrame:
    """Average rating per valid (non-NULL) release year."""
    sql = """
        SELECT m.release_year,
               ROUND(AVG(r.rating), 2) AS avg_rating,
               COUNT(r.rating)         AS vote_count
        FROM movies m
        INNER JOIN ratings r ON m.movie_id = r.movie_id
        WHERE m.release_year IS NOT NULL
        GROUP BY m.release_year
        ORDER BY m.release_year ASC;
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def get_genre_summary(db_path: Path) -> pd.DataFrame:
    """Average rating and vote count per genre (used by the bar chart)."""
    sql = """
        SELECT m.genre,
               ROUND(AVG(r.rating), 2) AS avg_rating,
               COUNT(r.rating)         AS vote_count
        FROM movies m
        INNER JOIN ratings r ON m.movie_id = r.movie_id
        GROUP BY m.genre
        ORDER BY avg_rating DESC;
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)
