# Class work: Food Delivery Orders Cleaner (Week 2, Day 1, Lab 2)

Cleans a messy orders CSV with pandas and shows the audit report in Streamlit.

- `web/app.py`: Streamlit UI. `web/orders_cleaner.py`: cleaning logic.
- `data/delivery_orders_raw.csv`: raw data (never edited).
- `my_labs/`: `delivery_orders_cleaned.csv` and `quality_report.json`.

Run: `pip install -r requirements.txt` then `cd web` and `streamlit run app.py`.
Unrated orders are kept because a missing rating is not an invalid order.
