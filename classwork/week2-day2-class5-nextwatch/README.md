# NextWatch: Movie ETL, SQL Analytics and Recommender (Class 5 project)

Messy movie catalog and rating logs in, clean data, honest rankings, SQL insights and recommendations out.

## Files
| File | Job |
|---|---|
| `etl.py` | Cleans `data/raw/` into `data/cleaned/` (`movies.db`, `ratings_cleaned.csv`, `quality_report.json`) |
| `queries.py` | Parameterized SQL: INNER JOIN + GROUP BY + HAVING, LEFT JOIN (unwatched), year trend |
| `recommender.py` | NumPy cosine similarity on 7-number movie vectors, Top N matches |
| `app.py` | Streamlit dashboard (ETL button, genre filter, Min Votes slider, recommender, 3 charts, 3 findings) |
| `tests/test_nextwatch.py` | pytest acceptance tests |

## Cleaning rules (zero silent data loss)
1. Genre labels (`" sci-fi "`, `"SciFi"`, `"ACTION"`) are stripped and mapped to canonical names.
2. Release years after 2026 (e.g. 2099) become NULL. The movie is kept.
3. Duplicate `(user_id, movie_id)` votes: keep the latest `rated_at`.
4. Ratings outside 1.0 to 5.0 are dropped and counted.

The audit log shows `kept + duplicates + invalid = raw` so every row is accounted for. `data/raw/` is never modified, and re-running the ETL gives identical outputs.

## Run
```bash
pip install -r requirements.txt
pytest -v
streamlit run app.py
```
The database is built automatically on first launch, or press **Run ETL Pipeline** in the ETL tab.

## Dashboard
- **Top movies:** ranking trap demo (min votes 1 vs 50), filtered table, unwatched movies
- **Recommender:** pick a movie, get the closest matches with match percentage
- **Charts and findings:** bar (axis starts at 0), scatter, line, and 3 findings with exact numbers
- **ETL pipeline:** run button with live log, audit metrics, before/after genres, downloadable report
