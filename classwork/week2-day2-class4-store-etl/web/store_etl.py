"""ETL + SQL logic for the Store ETL web app (no Streamlit code here, so it is easy to test)."""

import json
import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
DB_PATH = CLEAN_DIR / "store.db"


def extract(customers_src=RAW_DIR / "customers.csv", orders_src=RAW_DIR / "orders_raw.csv"):
    """EXTRACT: read the raw files (paths or uploaded files). Never modifies them."""
    return pd.read_csv(customers_src), pd.read_csv(orders_src)


def transform(orders: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """TRANSFORM: drop duplicate order_ids and non-positive prices, and count what was removed."""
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
    return clean, report


def load(customers: pd.DataFrame, orders: pd.DataFrame, report: dict, db_path: Path = DB_PATH) -> pd.DataFrame:
    """LOAD: replace the tables (idempotent), write the summary CSV and quality_report.json."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        customers.to_sql("customers", conn, if_exists="replace", index=False)
        orders.to_sql("orders", conn, if_exists="replace", index=False)
        summary = pd.read_sql_query(
            """
            SELECT c.city, COUNT(o.order_id) AS orders, SUM(o.amount_pkr) AS revenue_pkr
            FROM customers c INNER JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.city ORDER BY revenue_pkr DESC;
            """,
            conn,
        )
        report["db_customers_rows"] = int(conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0])
        report["db_orders_rows"] = int(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
    summary.to_csv(db_path.parent / "city_revenue_summary.csv", index=False)
    (db_path.parent / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return summary


def run_etl(customers_src=RAW_DIR / "customers.csv", orders_src=RAW_DIR / "orders_raw.csv"):
    """Run the whole pipeline. Returns (report, city_summary)."""
    customers, raw_orders = extract(customers_src, orders_src)
    clean_orders, report = transform(raw_orders)
    summary = load(customers, clean_orders, report)
    return report, summary


def get_zero_order_customers(conn: sqlite3.Connection) -> pd.DataFrame:
    """LEFT JOIN: customers with no orders (o.order_id IS NULL)."""
    return pd.read_sql_query(
        """
        SELECT c.customer_id, c.name, c.city
        FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id
        WHERE o.order_id IS NULL ORDER BY c.customer_id;
        """,
        conn,
    )


def get_active_customers(conn: sqlite3.Connection, min_orders: int) -> pd.DataFrame:
    """GROUP BY + parameterized HAVING: customers with at least min_orders orders."""
    return pd.read_sql_query(
        """
        SELECT c.customer_id, c.name, c.city,
               COUNT(o.order_id) AS order_count, SUM(o.amount_pkr) AS total_spent_pkr
        FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id
        GROUP BY c.customer_id, c.name, c.city
        HAVING COUNT(o.order_id) >= ?
        ORDER BY total_spent_pkr DESC;
        """,
        conn,
        params=(min_orders,),
    )
