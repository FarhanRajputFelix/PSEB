"""Smart Phone Finder: Week 2 assignment (Streamlit).

Pick a phone you like and the app finds the closest alternatives using
NumPy cosine similarity. Pandas handles loading, cleaning and filtering.

Run (from this folder, with the Week 2 venv active):
    streamlit run app.py
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

import phone_finder as pf

st.set_page_config(page_title="Smart Phone Finder", page_icon="📱", layout="wide")

# ---------------------------------------------------------------------------
# Styling. Colours use transparency so the page works in light AND dark theme.
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
.pf-hero {padding: 1.6rem 1.8rem; border-radius: 18px; margin-bottom: 1.2rem;
  background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%); color: #fff;}
.pf-hero h1 {margin: 0; font-size: 2rem; color: #fff; padding: 0;}
.pf-hero p {margin: .35rem 0 0; opacity: .92; font-size: 1.02rem;}
.pf-card {border: 1px solid rgba(128,128,128,.3); border-radius: 16px; padding: 1.1rem 1.2rem;
  background: rgba(128,128,128,.08); height: 100%; margin-bottom: .8rem;}
.pf-card.pf-selected {border-color: #7c3aed; background: rgba(124,58,237,.10);}
.pf-rank {display: inline-block; font-size: .75rem; font-weight: 700; letter-spacing: .04em;
  padding: .15rem .55rem; border-radius: 999px; background: #7c3aed; color: #fff;}
.pf-title {font-size: 1.15rem; font-weight: 700; margin: .5rem 0 .1rem;}
.pf-sub {opacity: .7; font-size: .85rem;}
.pf-match {font-size: 1.9rem; font-weight: 800; margin-top: .6rem; line-height: 1.1;}
.pf-match small {font-size: .85rem; font-weight: 500; opacity: .7;}
.pf-bar {height: 8px; border-radius: 99px; background: rgba(128,128,128,.25); margin: .4rem 0 .8rem; overflow: hidden;}
.pf-bar > div {height: 100%; border-radius: 99px; background: linear-gradient(90deg, #4f46e5, #db2777);}
.pf-price {font-weight: 700; font-size: 1.05rem;}
.pf-price small {font-weight: 400; opacity: .65;}
.pf-chips {margin: .6rem 0 .5rem;}
.pf-chip {display: inline-block; font-size: .78rem; padding: .18rem .6rem; margin: 0 .3rem .3rem 0;
  border-radius: 999px; border: 1px solid rgba(128,128,128,.35);}
.pf-foot {font-size: .82rem; opacity: .85;}
.pf-ok {color: #16a34a; font-weight: 600;}
.pf-no {color: #dc2626; font-weight: 600;}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def esc(value) -> str:
    """Escape text before putting it inside HTML."""
    return html.escape(str(value))


def rating_text(value) -> str:
    return "N/A" if pd.isna(value) else f"{float(value):.1f}"


def warranty_html(value: str) -> str:
    if value == "Yes":
        return '<span class="pf-ok">PTA warranty ✓</span>'
    if value == "No":
        return '<span class="pf-no">No PTA warranty</span>'
    return "PTA warranty unknown"


def phone_card(row: pd.Series, rank: int | None = None, selected: bool = False) -> str:
    """Build one phone card as a single-line HTML string (no indentation, so Markdown leaves it alone)."""
    badge = (
        f'<span class="pf-rank">#{rank}</span>'
        if rank
        else '<span class="pf-rank">YOUR PICK</span>'
    )
    match_block = ""
    if "match_pct" in row and not pd.isna(row["match_pct"]) and not selected:
        pct = float(row["match_pct"])
        match_block = (
            f'<div class="pf-match">{pct:.1f}% <small>match</small></div>'
            f'<div class="pf-bar"><div style="width:{max(0.0, min(pct, 100.0))}%"></div></div>'
        )
    chips = "".join(
        f'<span class="pf-chip">{esc(text)}</span>'
        for text in (
            f"{int(row['ram_gb'])} GB RAM",
            f"{int(row['storage_gb'])} GB storage",
            f"{int(row['battery_mah']):,} mAh",
            f"{int(row['camera_mp'])} MP",
        )
    )
    year = f" · {int(row['release_year'])}" if "release_year" in row and not pd.isna(row["release_year"]) else ""
    foot = f"★ {rating_text(row.get('rating'))} &nbsp;·&nbsp; {warranty_html(row.get('official_pta_warranty', 'Unknown'))}"
    css = "pf-card pf-selected" if selected else "pf-card"
    return (
        f'<div class="{css}">{badge}'
        f'<div class="pf-title">{esc(row["model"])}</div>'
        f'<div class="pf-sub">{esc(row["brand"])}{year}</div>'
        f"{match_block}"
        f'<div class="pf-price">PKR {int(row["price_pkr"]):,} <small>≈ ${int(row["price_usd"]):,}</small></div>'
        f'<div class="pf-chips">{chips}</div>'
        f'<div class="pf-foot">{foot}</div></div>'
    )


@st.cache_data(show_spinner=False)
def load_catalog(uploaded_bytes: bytes | None):
    """Load raw + cleaned data. Cached so the CSV isn't re-read on every click."""
    import io

    source = io.BytesIO(uploaded_bytes) if uploaded_bytes else pf.PHONES_CSV
    raw = pf.load_raw(source)
    missing = pf.missing_required_columns(raw)
    if missing:
        return raw, None, missing
    return raw, pf.clean_phones(raw, pf.load_brands()), []


# ---------------------------------------------------------------------------
# Sidebar: data source + filters
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Data")
    upload = st.file_uploader("Use your own phones CSV (optional)", type=["csv"])
    st.caption("Leave empty to use the built-in catalog of 16 phones.")

raw_df, df, missing_cols = load_catalog(upload.getvalue() if upload else None)
if df is None:
    st.error(f"Your CSV is missing required columns: {', '.join(missing_cols)}")
    st.stop()

with st.sidebar:
    st.header("Find similar phones")
    selected_model = st.selectbox("Phone you like", df["model"].tolist())
    top_n = st.slider("Number of matches", 1, 8, 4)

    st.header("Filters")
    max_budget = st.number_input(
        "Max budget (PKR)", min_value=0, value=0, step=10_000, help="0 means any price."
    )
    brand_choice = st.multiselect(
        "Brands", sorted(df["brand"].unique()), placeholder="All brands"
    )
    min_ram = st.select_slider(
        "Minimum RAM (GB)", options=[0, *sorted(df["ram_gb"].unique().tolist())], value=0
    )
    sort_by = st.radio(
        "Sort results by", ["Best match", "Price: low to high", "Price: high to low"]
    )

# ---------------------------------------------------------------------------
# Compute results
# ---------------------------------------------------------------------------
chosen = df[df["model"] == selected_model].iloc[0]
ranked = pf.find_similar_phones(df, selected_model)
filtered = pf.apply_filters(ranked, max_budget, brand_choice, min_ram)
results = filtered.head(top_n).copy()
results["rank"] = range(1, len(results) + 1)  # similarity rank, kept even if the user re-sorts
if sort_by == "Price: low to high":
    results = results.sort_values("price_pkr")
elif sort_by == "Price: high to low":
    results = results.sort_values("price_pkr", ascending=False)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="pf-hero"><h1>📱 Smart Phone Finder</h1>'
    "<p>Tell us the phone you like. We rank the closest alternatives by price, RAM, storage, "
    "battery and camera using cosine similarity.</p></div>",
    unsafe_allow_html=True,
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Phones in catalog", len(df))
k2.metric("Brands", df["brand"].nunique())
k3.metric("Matches after filters", len(filtered))
k4.metric("Cheapest in catalog", f"PKR {int(df['price_pkr'].min()):,}")

tab_find, tab_compare, tab_browse, tab_quality = st.tabs(
    ["🔍 Closest matches", "⚖️ Head to head", "📚 Browse catalog", "🧹 Data quality"]
)

# ---------------------------------------------------------------------------
# Tab 1: closest matches
# ---------------------------------------------------------------------------
with tab_find:
    st.markdown(phone_card(chosen, selected=True), unsafe_allow_html=True)

    if results.empty:
        st.warning(
            "No phones match your filters. Raise the budget, clear the brand filter, "
            "or lower the minimum RAM."
        )
    else:
        if len(filtered) < top_n:
            st.info(f"Only {len(filtered)} phone(s) match your filters.")
        st.subheader(f"Top {len(results)} closest alternatives")
        per_row = 3
        records = [row for _, row in results.iterrows()]
        for start in range(0, len(records), per_row):
            cols = st.columns(per_row)
            for col, row in zip(cols, records[start : start + per_row]):
                with col:
                    st.markdown(phone_card(row, rank=int(row["rank"])), unsafe_allow_html=True)

        st.subheader("Match score by phone")
        st.bar_chart(results.set_index("model")["match_pct"], horizontal=True)

        table = results[
            ["model", "brand", "price_pkr", "price_usd", "ram_gb", "storage_gb",
             "battery_mah", "camera_mp", "rating", "official_pta_warranty", "match_pct"]
        ].rename(
            columns={
                "model": "Phone",
                "brand": "Brand",
                "price_pkr": "Price (PKR)",
                "price_usd": "Price (USD)",
                "ram_gb": "RAM",
                "storage_gb": "Storage",
                "battery_mah": "Battery",
                "camera_mp": "Camera",
                "rating": "Rating",
                "official_pta_warranty": "PTA warranty",
                "match_pct": "Match",
            }
        )
        with st.expander("Full comparison table", expanded=False):
            st.dataframe(
                table,
                hide_index=True,
                column_config={
                    "Price (PKR)": st.column_config.NumberColumn(format="localized"),
                    "Price (USD)": st.column_config.NumberColumn(format="$%d"),
                    "RAM": st.column_config.NumberColumn(format="%d GB"),
                    "Storage": st.column_config.NumberColumn(format="%d GB"),
                    "Battery": st.column_config.NumberColumn(format="localized"),
                    "Camera": st.column_config.NumberColumn(format="%d MP"),
                    "Rating": st.column_config.NumberColumn(format="%.1f"),
                    "Match": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
                },
            )
        st.download_button(
            "⬇️ Download these matches (CSV)",
            table.to_csv(index=False).encode("utf-8"),
            file_name=f"matches_for_{selected_model.replace(' ', '_')}.csv",
            mime="text/csv",
        )

# ---------------------------------------------------------------------------
# Tab 2: head to head
# ---------------------------------------------------------------------------
with tab_compare:
    if results.empty:
        st.info("Nothing to compare yet. Adjust the filters so at least one match shows up.")
    else:
        rival_name = st.selectbox("Compare your pick with", results["model"].tolist())
        rival = results[results["model"] == rival_name].iloc[0]
        st.caption(f"Green or red arrows show how **{rival_name}** differs from **{selected_model}**.")

        specs = [
            ("Price (PKR)", "price_pkr", "PKR {:,}", "inverse"),
            ("RAM", "ram_gb", "{} GB", "normal"),
            ("Storage", "storage_gb", "{} GB", "normal"),
            ("Battery", "battery_mah", "{:,} mAh", "normal"),
            ("Camera", "camera_mp", "{} MP", "normal"),
        ]
        cols = st.columns(len(specs))
        for col, (label, key, fmt, color) in zip(cols, specs):
            diff = int(rival[key]) - int(chosen[key])
            col.metric(
                label,
                fmt.format(int(rival[key])),
                delta=f"{diff:+,}" if diff else "same",
                delta_color=color if diff else "off",
            )
        st.markdown(
            f"**Similarity:** {rival['match_pct']:.1f}%  |  "
            f"**Rating:** {rating_text(rival['rating'])} vs {rating_text(chosen['rating'])}  |  "
            f"**PTA warranty:** {rival['official_pta_warranty']} vs {chosen['official_pta_warranty']}"
        )

# ---------------------------------------------------------------------------
# Tab 3: browse catalog
# ---------------------------------------------------------------------------
with tab_browse:
    query = st.text_input("Search by model or brand", placeholder="e.g. Samsung, Pro, iPhone")
    view = df
    if query:
        mask = df["model"].str.contains(query, case=False, regex=False) | df["brand"].str.contains(
            query, case=False, regex=False
        )
        view = df[mask]
    st.caption(f"Showing {len(view)} of {len(df)} phones")
    st.dataframe(
        view.drop(columns=["phone_id"], errors="ignore"),
        hide_index=True,
        column_config={
            "price_pkr": st.column_config.NumberColumn("Price (PKR)", format="localized"),
            "price_usd": st.column_config.NumberColumn("Price (USD)", format="$%d"),
            "ram_gb": st.column_config.NumberColumn("RAM", format="%d GB"),
            "storage_gb": st.column_config.NumberColumn("Storage", format="%d GB"),
            "battery_mah": st.column_config.NumberColumn("Battery", format="localized"),
            "camera_mp": st.column_config.NumberColumn("Camera", format="%d MP"),
            "rating": st.column_config.NumberColumn("Rating", format="%.1f"),
        },
    )

# ---------------------------------------------------------------------------
# Tab 4: data quality (Lab 1, menu option 4)
# ---------------------------------------------------------------------------
with tab_quality:
    st.markdown("Checks run on the **raw** CSV, before any cleaning.")
    q1, q2, q3 = st.columns(3)
    q1.metric("Rows", raw_df.shape[0])
    q2.metric("Columns", raw_df.shape[1])
    q3.metric("Missing values", int(raw_df.isna().sum().sum()))

    left, right = st.columns(2)
    with left:
        st.subheader("Missing values per column")
        missing = raw_df.isna().sum().rename("missing").to_frame()
        st.dataframe(missing[missing["missing"] > 0] if missing["missing"].any() else missing)
        for col in raw_df.columns[raw_df.isna().any()]:
            who = raw_df.loc[raw_df[col].isna(), "model"].tolist()
            st.warning(f"`{col}` is missing for: {', '.join(map(str, who))}")
    with right:
        st.subheader("Brand names (raw)")
        brands_raw = pd.DataFrame({"brand (raw)": raw_df["brand"].astype(str).map(repr).unique()})
        st.dataframe(brands_raw, hide_index=True)
        padded = raw_df["brand"].astype(str).str.strip() != raw_df["brand"].astype(str)
        if padded.any():
            st.warning(
                f"{int(padded.sum())} brand value(s) have extra spaces, e.g. "
                f"{repr(raw_df.loc[padded, 'brand'].iloc[0])}."
            )

    st.subheader("What the app fixes for you")
    st.markdown(
        "- Strips spaces from `model` and `brand` (`\" Samsung \"` becomes `\"Samsung\"`).\n"
        f"- Adds `price_usd = price_pkr / {pf.PKR_PER_USD}`, rounded to a whole number.\n"
        "- Merges `brands.json` to add `country` and `official_pta_warranty`.\n"
        "- Leaves missing ratings empty and shows them as **N/A** instead of guessing a value."
    )
