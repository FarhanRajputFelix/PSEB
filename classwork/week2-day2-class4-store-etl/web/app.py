"""
Week 2, Day 2: Lab 4 Web App: Store SQL & ETL Pipeline (Streamlit)
===================================================================
Run (from this folder):  streamlit run app.py

UI lives here; ETL and SQL logic lives in store_etl.py.
"""

import json
import sqlite3
import time

import pandas as pd
import streamlit as st

import store_etl as etl

st.set_page_config(page_title="Store ETL Pipeline", layout="wide")
st.title("Store SQL & ETL Pipeline")
st.caption("Extract raw CSVs, transform (remove duplicates and bad prices), load into SQLite, then query with SQL.")

# ---- Sidebar: data source ----
with st.sidebar:
    st.header("Data source")
    use_upload = st.toggle("Upload my own CSVs", value=False)
    cust_file = ord_file = None
    if use_upload:
        cust_file = st.file_uploader("customers.csv", type=["csv"])
        ord_file = st.file_uploader("orders_raw.csv", type=["csv"])
    else:
        st.caption("Using data/raw/customers.csv and data/raw/orders_raw.csv (never modified).")

customers_src = cust_file if use_upload else etl.RAW_DIR / "customers.csv"
orders_src = ord_file if use_upload else etl.RAW_DIR / "orders_raw.csv"
if use_upload and (cust_file is None or ord_file is None):
    st.info("Upload both CSV files in the sidebar, or switch the toggle off to use the built-in data.")
    st.stop()

raw_customers, raw_orders = etl.extract(customers_src, orders_src)
with st.expander(f"Step 1, EXTRACT: raw data ({len(raw_customers)} customers, {len(raw_orders)} orders, untouched)"):
    a, b = st.columns(2)
    a.dataframe(raw_customers, hide_index=True, width="stretch")
    b.dataframe(raw_orders, hide_index=True, width="stretch")

# ---- Run the pipeline ----
if st.button("Run ETL Pipeline", type="primary"):
    previous = st.session_state.get("last_report")
    with st.status("Running ETL...", expanded=True) as status:
        st.write("EXTRACT: reading raw files...")
        time.sleep(0.3)
        st.write("TRANSFORM: removing duplicate order IDs and prices <= 0...")
        time.sleep(0.3)
        st.write("LOAD: replacing tables in store.db and writing quality_report.json...")
        report, summary = etl.run_etl(customers_src, orders_src)
        status.update(label="ETL complete", state="complete", expanded=False)
    st.session_state["last_report"] = report
    st.session_state["summary"] = summary
    st.session_state["run_count"] = st.session_state.get("run_count", 0) + 1
    st.session_state["same_as_previous"] = None if previous is None else previous == report

if "last_report" not in st.session_state:
    st.info("Click **Run ETL Pipeline** to clean the data and build the SQLite database.")
    st.stop()

report = st.session_state["last_report"]
runs = st.session_state["run_count"]

# ---- Quality report + idempotency check ----
st.subheader("Quality report")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Raw orders", report["raw_orders"])
k2.metric("Duplicates removed", report["duplicates_removed"])
k3.metric("Negative prices removed", report["negative_prices_removed"])
k4.metric("Clean orders", report["clean_orders"])

same = st.session_state["same_as_previous"]
if same is None:
    st.info("Run the pipeline again to check idempotency: the counts should not change.")
elif same:
    st.success(f"Idempotent: run #{runs} gave exactly the same counts as run #{runs - 1} (no duplicated rows).")
else:
    st.error("Counts changed between runs. The pipeline is not idempotent!")

left, right = st.columns([2, 1])
with left:
    st.subheader("City revenue summary")
    st.dataframe(st.session_state["summary"], hide_index=True, width="stretch")
with right:
    st.json(report)
    st.download_button("Download quality_report.json", json.dumps(report, indent=2), "quality_report.json", "application/json")

# ---- SQL queries on the loaded database ----
st.divider()
st.subheader("SQL queries on store.db")
with sqlite3.connect(etl.DB_PATH) as conn:
    q1, q2 = st.columns(2)
    with q1:
        st.markdown("**LEFT JOIN: customers with zero orders**")
        st.code("WHERE o.order_id IS NULL", language="sql")
        st.dataframe(etl.get_zero_order_customers(conn), hide_index=True, width="stretch")
    with q2:
        st.markdown("**GROUP BY + HAVING: active customers**")
        min_orders = st.number_input("Minimum orders (the ? parameter)", min_value=0, max_value=20, value=2, step=1)
        st.code("HAVING COUNT(o.order_id) >= ?", language="sql")
        st.dataframe(etl.get_active_customers(conn, int(min_orders)), hide_index=True, width="stretch")

with st.expander("Lab 4 tasks covered"):
    st.markdown(
        "1. LEFT JOIN for customers with zero orders\n"
        "2. Parameterized HAVING with `get_active_customers(conn, min_orders)`\n"
        "3. `quality_report.json` with raw, duplicate, negative and clean counts\n"
        "4. Idempotency: press **Run ETL Pipeline** twice and compare"
    )
