# Class work: Store SQL & ETL Pipeline (Week 2, Day 2, Lab 4)

Two versions of the same lab:

- `cli/lab4_store_etl.py`: command-line version. Run: `python cli/lab4_store_etl.py`
- `web/`: Streamlit version (`app.py` UI, `store_etl.py` logic). Run: `cd web` then `streamlit run app.py`

Both read `data/raw/` (never modified) and write to `data/cleaned/`:
`store.db`, `city_revenue_summary.csv`, `quality_report.json`.

Covers: LEFT JOIN for customers with zero orders, parameterized HAVING query, quality report,
and idempotent loading (run twice, same result).

Install: `pip install -r requirements.txt`
