# Class work: Store SQL & ETL Pipeline (Week 2, Day 2, Lab 4)

`my_labs/lab4_store_etl.py` extends the class ETL script with a LEFT JOIN (customers with zero orders),
a parameterized HAVING query `get_active_customers(conn, min_orders)`, a `quality_report.json`,
and idempotent loading (run it twice, same result).

Run from this folder: `python my_labs/lab4_store_etl.py`  (needs only pandas).
`data/raw/` is never modified; outputs go to `data/cleaned/`.
