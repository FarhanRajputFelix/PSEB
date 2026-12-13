"""
Week 2, Day 1 — Class 2 Web App: Food Delivery Orders Cleaner (Streamlit)
=========================================================================
Run: streamlit run week2/day1/03_data_cleaning/web/app.py

Clean separation of concerns:
- UI lives here (03_data_cleaning/web/app.py)
- Pandas cleaning logic lives in 03_data_cleaning/web/orders_cleaner.py
"""

import json
import time
import pandas as pd
import streamlit as st

from orders_cleaner import starter_clean

st.set_page_config(page_title="Orders Data Cleaner", layout="wide")
st.title("Food Delivery Orders Cleaner")
st.caption("Mini Application: Upload a messy orders CSV, watch the cleaning pipeline run step by step, and inspect the audit report.")

uploaded = st.file_uploader("Upload messy orders CSV (e.g., 03_data_cleaning/data/delivery_orders_raw.csv)", type=["csv"])
if uploaded is None:
    st.info("Upload `delivery_orders_raw.csv` above to preview raw rows and run the cleaning pipeline.")
    st.stop()

ORDER_LABELS = {
    "order_id": "Order ID",
    "city": "City",
    "category": "Category",
    "order_date": "Order Date",
    "order_total_pkr": "Order Total (PKR)",
    "delivery_mins": "Delivery Time",
    "status": "Status",
    "delivery_rating": "Rating (1-5)",
}

raw_df = pd.read_csv(uploaded)
with st.expander(f"Preview Raw Data ({len(raw_df)} rows — untouched)", expanded=False):
    st.dataframe(raw_df.head(15).rename(columns=ORDER_LABELS), use_container_width=True, hide_index=True)

if st.button("Run Cleaning Pipeline", type="primary"):
    with st.status("Running data cleaning pipeline...", expanded=True) as status:
        st.write("1. Parsing CSV and profiling schema...")
        time.sleep(0.35)
        st.write(f"   Found {len(raw_df)} raw rows and {int(raw_df.duplicated().sum())} exact duplicates.")
        time.sleep(0.35)
        st.write("2. Removing duplicates, stripping whitespace, and parsing mixed dates...")
        cleaned_df, report = starter_clean(raw_df)
        time.sleep(0.35)
        st.write("3. Checking remaining validation issues...")
        time.sleep(0.3)
        status.update(label="Cleaning run complete!", state="complete", expanded=False)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Raw Rows", report["raw_rows"])
    k2.metric("Duplicates Removed", report["duplicates_removed"])
    k3.metric("Bad Numeric Dropped", report["non_numeric_totals_dropped"])
    k4.metric("Output Rows", report["clean_rows"])

    neg_count = int((cleaned_df["order_total_pkr"] <= 0).sum())
    extreme_count = int((cleaned_df["order_total_pkr"] > 20000).sum())
    bad_ratings = int(
        (cleaned_df["delivery_rating"].notna() & ((cleaned_df["delivery_rating"] < 1.0) | (cleaned_df["delivery_rating"] > 5.0))).sum()
    )
    unmapped_cities = sorted(cleaned_df["city"].unique().tolist())

    if neg_count or extreme_count or bad_ratings or len(unmapped_cities) > 3:
        st.warning(
            f"**Remaining Lab 2 Issues Detected:** {len(unmapped_cities)} raw city variants · "
            f"{neg_count} negative prices · {extreme_count} extreme price outliers · "
            f"{bad_ratings} out-of-range ratings. Fix these in `03_data_cleaning/web/orders_cleaner.py` and re-run!"
        )
    else:
        st.success("All validation checks passed with zero silent data loss!")

    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("Cleaned Output Preview")
        st.dataframe(
            cleaned_df.head(20).rename(columns=ORDER_LABELS),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Order Date": st.column_config.DateColumn("Order Date", format="YYYY-MM-DD"),
                "Order Total (PKR)": st.column_config.NumberColumn("Order Total (PKR)", format="localized"),
                "Delivery Time": st.column_config.NumberColumn("Delivery Time", format="%d min"),
                "Rating (1-5)": st.column_config.NumberColumn("Rating (1-5)", format="%.1f ★"),
            },
        )
    with c2:
        st.subheader("quality_report.json")
        st.json(report)
        st.download_button(
            "Download Cleaned CSV",
            data=cleaned_df.to_csv(index=False),
            file_name="delivery_orders_cleaned.csv",
            mime="text/csv",
        )
        st.download_button(
            "Download quality_report.json",
            data=json.dumps(report, indent=2),
            file_name="quality_report.json",
            mime="application/json",
        )
else:
    st.info("Click **Run Cleaning Pipeline** above to watch the step-by-step cleaning log and quality report.")

st.divider()
with st.expander("Lab 2 Exercise: Cleaning Rules to Fix in orders_cleaner.py", expanded=False):
    st.markdown(
        """
Edit `03_data_cleaning/web/orders_cleaner.py` and re-run the pipeline until the yellow warning turns **green**:
1. **Normalize Cities:** Map `"khi"` -> `"Karachi"`, `"lhr"` -> `"Lahore"`, `"isb"` -> `"Islamabad"` so only 3 clean cities remain.
2. **Validate Prices (Domain + IQR):** Drop negative totals (`<= 0`) and extreme outliers above `Q3 + 1.5 * IQR`, logging exact dropped counts in `report`.
3. **Fix Invalid Ratings Without Silent Data Loss:** Set ratings outside `[1.0, 5.0]` (like `9.0`) to `pd.NA`, and **keep** the 84 unrated orders (do NOT call blind `clean.dropna()`).
4. **Verify Audit Log:** Confirm `quality_report.json` accounts for every dropped or modified row.
        """
    )
