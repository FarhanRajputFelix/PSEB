"""Pure Pandas data cleaning service for the Food Delivery Orders Cleaner app."""

import pandas as pd

CITY_MAP = {
    "karachi": "Karachi", "khi": "Karachi",
    "lahore": "Lahore", "lhr": "Lahore",
    "islamabad": "Islamabad", "isb": "Islamabad",
}


def starter_clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Starter cleaning pipeline (leaves Lab 2 validation tasks for students to complete)."""
    report = {"raw_rows": len(df)}
    clean = df.copy()

    # Step 1: Remove exact duplicates
    before = len(clean)
    clean = clean.drop_duplicates()
    report["duplicates_removed"] = before - len(clean)

    # Step 2: Strip whitespace on category & title-case it
    clean["category"] = clean["category"].str.strip().str.title()

    # Step 3: Parse mixed dates & numeric totals
    clean["order_date"] = pd.to_datetime(clean["order_date"], format="mixed", dayfirst=True)
    clean["order_total_pkr"] = pd.to_numeric(clean["order_total_pkr"], errors="coerce")
    bad_numeric = int(clean["order_total_pkr"].isna().sum())
    clean = clean.dropna(subset=["order_total_pkr"])
    report["non_numeric_totals_dropped"] = bad_numeric

    # Step 4 (Lab 2 Task 1): normalize city names (khi/KHI/ lahore -> Karachi/Lahore/Islamabad)
    clean["city"] = clean["city"].str.strip().str.lower().map(CITY_MAP)

    # Step 5 (Lab 2 Task 2a): domain rule, prices must be positive
    neg_mask = clean["order_total_pkr"] <= 0
    report["negative_totals_dropped"] = int(neg_mask.sum())
    clean = clean[~neg_mask]

    # Step 6 (Lab 2 Task 2b): drop price outliers using the IQR rule
    q1, q3 = clean["order_total_pkr"].quantile([0.25, 0.75])
    upper_bound = q3 + 1.5 * (q3 - q1)
    out_mask = clean["order_total_pkr"] > upper_bound
    report["outlier_totals_dropped"] = int(out_mask.sum())
    clean = clean[~out_mask]

    # Step 7 (Lab 2 Task 3): invalid ratings become NA. Never dropna(): unrated orders are real orders.
    bad_rating = clean["delivery_rating"].notna() & ~clean["delivery_rating"].between(1.0, 5.0)
    report["invalid_ratings_nulled"] = int(bad_rating.sum())
    clean.loc[bad_rating, "delivery_rating"] = pd.NA
    report["unrated_orders_preserved"] = int(clean["delivery_rating"].isna().sum())

    report["clean_rows"] = len(clean)
    return clean, report
