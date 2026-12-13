"""
Week 2, Day 2: Lab 4, Extended Store SQL & ETL Pipeline
=======================================================
Run (from the class folder):  python my_labs/lab4_store_etl.py

1. EXTRACT   read untouched files from data/raw/
2. TRANSFORM remove duplicate orders and invalid (<= 0) prices
3. LOAD      write clean tables to data/cleaned/store.db + summary CSV + quality_report.json
Plus: LEFT JOIN (customers with zero orders) and a parameterized HAVING query.
Running it twice gives identical results (idempotent): tables are replaced, never appended.
"""

import json
import logging
import sqlite3
from pathlib import Path

import pandas as pd

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
log = logging.getLogger("store_etl")

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
DB_PATH = CLEAN_DIR / "store.db"


def extract() -> tuple[pd.DataFrame, pd.DataFrame]:
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    orders = pd.read_csv(RAW_DIR / "orders_raw.csv")
    log.info("EXTRACT: loaded %d customers and %d raw orders", len(customers), len(orders))
    return customers, orders


def transform(orders: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return clean orders plus the counts needed for quality_report.json."""
    clean = orders.drop_duplicates(subset=["order_id"]).copy()
    duplicates_removed = len(orders) - len(clean)
    negative_prices_removed = int((clean["amount_pkr"] <= 0).sum())
    clean = clean[clean["amount_pkr"] > 0]
    report = {
        "raw_orders": len(orders),
        "duplicates_removed": duplicates_removed,
        "negative_prices_removed": negative_prices_removed,
        "clean_orders": len(clean),
    }
    log.info(
        "TRANSFORM: removed %d duplicate(s) and %d negative price(s) -> %d clean orders",
        duplicates_removed, negative_prices_removed, len(clean),
    )
    return clean, report


def get_zero_order_customers(conn: sqlite3.Connection) -> pd.DataFrame:
    """Task 2: LEFT JOIN, keep customers with no matching order (o.order_id IS NULL)."""
    return pd.read_sql_query(
        """
        SELECT c.customer_id, c.name, c.city
        FROM customers c
        LEFT JOIN orders o ON c.customer_id = o.customer_id
        WHERE o.order_id IS NULL
        ORDER BY c.customer_id;
        """,
        conn,
    )


def get_active_customers(conn: sqlite3.Connection, min_orders: int) -> pd.DataFrame:
    """Task 3: GROUP BY + parameterized HAVING (the ? placeholder prevents SQL injection)."""
    return pd.read_sql_query(
        """
        SELECT c.customer_id, c.name, c.city,
               COUNT(o.order_id) AS order_count,
               SUM(o.amount_pkr) AS total_spent_pkr
        FROM customers c
        LEFT JOIN orders o ON c.customer_id = o.customer_id
        GROUP BY c.customer_id, c.name, c.city
        HAVING COUNT(o.order_id) >= ?
        ORDER BY total_spent_pkr DESC;
        """,
        conn,
        params=(min_orders,),
    )


def load(customers: pd.DataFrame, orders: pd.DataFrame, report: dict) -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        # if_exists="replace" is what makes re-runs idempotent (no duplicated rows).
        customers.to_sql("customers", conn, if_exists="replace", index=False)
        orders.to_sql("orders", conn, if_exists="replace", index=False)

        summary = pd.read_sql_query(
            """
            SELECT c.city, COUNT(o.order_id) AS orders, SUM(o.amount_pkr) AS revenue_pkr
            FROM customers c
            INNER JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.city
            ORDER BY revenue_pkr DESC;
            """,
            conn,
        )
        summary.to_csv(CLEAN_DIR / "city_revenue_summary.csv", index=False)

        report["db_customers_rows"] = int(conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0])
        report["db_orders_rows"] = int(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])

        print("\n=== City Revenue Summary ===")
        print(summary.to_string(index=False))
        print("\n=== Customers with ZERO orders (LEFT JOIN ... IS NULL) ===")
        print(get_zero_order_customers(conn).to_string(index=False))
        print("\n=== Active customers (HAVING COUNT >= 2) ===")
        print(get_active_customers(conn, min_orders=2).to_string(index=False))

    # Task 4: quality report
    with open(CLEAN_DIR / "quality_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    log.info("LOAD: wrote %s, summary CSV and quality_report.json", DB_PATH.name)


def main() -> None:
    customers, raw_orders = extract()
    clean_orders, report = transform(raw_orders)
    load(customers, clean_orders, report)


if __name__ == "__main__":
    main()
