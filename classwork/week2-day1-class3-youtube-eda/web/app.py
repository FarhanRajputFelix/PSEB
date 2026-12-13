"""
Week 2, Day 1 — Class 3 Web App: YouTube Trending EDA Explorer (Streamlit)
==========================================================================
Run: streamlit run week2/day1/04_eda_and_visualization/web/app.py

Upload youtube_trending.csv to inspect category summaries and live
Matplotlib/Seaborn charts in the browser.
"""

import time
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

st.set_page_config(page_title="YouTube Trending EDA", layout="wide")
st.title("YouTube Trending Videos EDA")
st.caption("Mini Application: Upload a YouTube CSV, compare honest vs truncated axes, and inspect 3 chart types live.")

uploaded = st.file_uploader("Upload YouTube CSV (e.g., 04_eda_and_visualization/data/youtube_trending.csv)", type=["csv"])
if uploaded is None:
    st.info("Upload `youtube_trending.csv` above to run EDA summaries and render charts.")
    st.stop()

with st.status("Loading dataset & computing EDA summaries...", expanded=True) as status:
    st.write("Parsing CSV and calculating engagement metrics...")
    time.sleep(0.3)
    df = pd.read_csv(uploaded)
    df["like_rate_pct"] = (df["likes"] / df["views"] * 100).round(2)
    status.update(label=f"Loaded {len(df)} videos!", state="complete", expanded=False)

honest_axis = st.toggle("Start Bar Chart Y-Axis at 0 (Honest Scale)", value=False)
if not honest_axis:
    st.warning("Truncated Y-Axis Active! Notice how Education looks tiny compared to Cricket when the axis starts at 120,000.")

summary = (
    df.groupby("category", as_index=False)
    .agg(
        videos=("video_id", "count"),
        avg_views=("views", "mean"),
        median_views=("views", "median"),
        avg_like_rate=("like_rate_pct", "mean"),
    )
    .sort_values("avg_views", ascending=False)
    .round(1)
)

st.subheader("Category Summary Table")
summary_display = summary.rename(columns={
    "category": "Category",
    "videos": "Videos",
    "avg_views": "Average Views",
    "median_views": "Median Views",
    "avg_like_rate": "Avg Like Rate",
})
st.dataframe(
    summary_display,
    width="stretch",
    hide_index=True,
    column_config={
        "Videos": st.column_config.NumberColumn("Videos", format="localized"),
        "Average Views": st.column_config.NumberColumn("Average Views", format="localized"),
        "Median Views": st.column_config.NumberColumn("Median Views", format="localized"),
        "Avg Like Rate": st.column_config.NumberColumn("Avg Like Rate", format="%.1f%%"),
    },
)

sns.set_theme(style="whitegrid")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**1. Bar Chart: Avg Views by Category**")
    fig, ax = plt.subplots(figsize=(5.5, 4))
    sns.barplot(data=summary, x="category", y="avg_views", hue="category", legend=False, ax=ax, palette="viridis")
    ax.set_title("Average Views by Category")
    ax.set_xlabel("Category")
    ax.set_ylabel("Avg Views")
    ax.tick_params(axis="x", rotation=30)
    if honest_axis:
        ax.set_ylim(0, summary["avg_views"].max() * 1.15)
    else:
        ax.set_ylim(120000, summary["avg_views"].max() * 1.05)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

with col2:
    st.markdown("**2. Scatter Plot: Views vs Likes**")
    categories = sorted(df["category"].unique())
    picked = st.multiselect("Filter categories (pick 1 or 2 to compare)", categories, default=categories)
    scatter_df = df[df["category"].isin(picked)] if picked else df
    fig, ax = plt.subplots(figsize=(5.5, 4))
    sns.scatterplot(data=scatter_df, x="views", y="likes", hue="category", alpha=0.8, ax=ax)
    ax.set_title("Views vs Likes")
    ax.set_xlabel("Views")
    ax.set_ylabel("Likes")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

with col3:
    st.markdown("**3. Line Chart: Avg Views by Upload Hour**")
    by_hour = df.groupby("upload_hour", as_index=False)["views"].mean()
    fig, ax = plt.subplots(figsize=(5.5, 4))
    sns.lineplot(data=by_hour, x="upload_hour", y="views", marker="o", linewidth=2.5, ax=ax)
    ax.set_title("Avg Views by Upload Hour (24h)")
    ax.set_xlabel("Upload Hour")
    ax.set_ylabel("Avg Views")
    ax.set_ylim(0, by_hour["views"].max() * 1.15)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

st.divider()
st.subheader("4th Chart: Distributions")
left, right = st.columns(2)
with left:
    st.markdown("**Histogram: Video Duration (minutes)**")
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.histplot(data=df, x="duration_min", bins=15, ax=ax, color="#4c72b0")
    ax.set_title("Distribution of Video Duration")
    ax.set_xlabel("Duration (minutes)")
    ax.set_ylabel("Number of videos")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
with right:
    st.markdown("**Box Plot: Views by Category**")
    fig, ax = plt.subplots(figsize=(6, 4))
    order = summary["category"].tolist()
    sns.boxplot(data=df, x="category", y="views", order=order, hue="category", legend=False, ax=ax, palette="viridis")
    ax.set_title("Views by Category")
    ax.set_xlabel("Category")
    ax.set_ylabel("Views")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# Task 4: evidence-based findings, numbers computed from the data
top, bottom = summary.iloc[0], summary.iloc[-1]
best_like = summary.sort_values("avg_like_rate", ascending=False).iloc[0]
evening = df[df["upload_hour"].between(18, 22)]["views"].mean()
daytime = df[~df["upload_hour"].between(18, 22)]["views"].mean()
evening_pct = (evening / daytime - 1) * 100
st.subheader("Findings")
st.markdown(
    f"""
1. **{top['category']} leads on reach.** It averages {top['avg_views']:,.0f} views across {int(top['videos'])} videos,
   about {top['avg_views'] / bottom['avg_views']:.1f}x {bottom['category']} ({bottom['avg_views']:,.0f}).
   With an honest y-axis starting at 0, the gap is large but not extreme; the truncated axis exaggerates it.
2. **Most views does not mean most engagement.** {best_like['category']} has the highest average like rate
   ({best_like['avg_like_rate']:.1f}%) but only {best_like['avg_views']:,.0f} average views, while {top['category']}
   has a {top['avg_like_rate']:.1f}% like rate. Audience size or topic mix could explain this; the data does not prove why.
3. **Upload time.** Evening uploads (18:00 to 22:00) averaged {evening:,.0f} views vs {daytime:,.0f} for other hours
   ({evening_pct:+.1f}%), though channel size or topic mix could also contribute.
"""
)

st.divider()
with st.expander("Lab 3 Exercise: EDA & Visualization Tasks", expanded=False):
    st.markdown(
        """
**My answer to task 1:** Starting the y-axis at 120,000 makes Education (about 143k) look tiny next to Cricket (about 434k), a visual gap of roughly 8x, when the real ratio is about 3x.

1. **Spot the Misleading Chart:** Toggle **Start Bar Chart Y-Axis at 0** off and on, then explain in 1 sentence how truncating the axis distorts Education vs Cricket.
2. **Add a 4th Chart (Histogram or Box Plot):** Plot `duration_min` (histogram) or `views` by `category` (box plot) in a new section below.
3. **Add a Category Filter:** Let users filter the Scatter Plot to a single category or compare two categories side by side.
4. **Write 3 Evidence-Based Findings:** Add a `st.markdown(...)` findings box citing exact numbers from the summary table (without claiming unproven causation).
        """
    )
