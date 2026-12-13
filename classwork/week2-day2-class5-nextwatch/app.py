"""
NextWatch: Movie ETL Pipeline, SQLite Analytics & AI Recommender (Streamlit)
============================================================================
Run (from this folder):  streamlit run app.py

app.py is only the UI. The logic lives in etl.py, queries.py and recommender.py,
so pytest can test it without Streamlit.
"""

import html
import io
import json
import sqlite3
import time

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from etl import DEFAULT_DB_PATH, DEFAULT_REPORT_PATH, RAW_DIR, run_etl
from queries import get_genre_summary, get_ranked_movies, get_unwatched_movies, get_year_trend
from recommender import recommend_movies

st.set_page_config(page_title="NextWatch", page_icon="🎬", layout="wide")

GENRES = ["All", "Sci-Fi", "Action", "Drama", "Thriller", "Comedy"]
GENRE_COLORS = {
    "Sci-Fi": "#38bdf8", "Action": "#f97316", "Drama": "#a78bfa",
    "Thriller": "#f43f5e", "Comedy": "#facc15",
}
MUTED = "#8b93a1"

# ---------------------------------------------------------------------------
# Styling (rgba colours so it also works in light mode)
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
.block-container {padding-top: 1.6rem; max-width: 1250px;}
.nw-hero {padding: 1.8rem 2rem; border-radius: 20px; margin-bottom: 1.2rem; color: #fff;
  background: radial-gradient(circle at 85% 20%, rgba(250,204,21,.35), transparent 40%),
              linear-gradient(120deg, #7f1d1d 0%, #be123c 45%, #1e1b4b 100%);}
.nw-hero h1 {margin: 0; padding: 0; font-size: 2.3rem; letter-spacing: -.02em; color: #fff;}
.nw-hero p {margin: .4rem 0 0; font-size: 1.02rem; opacity: .92; max-width: 760px;}
.nw-card {border: 1px solid rgba(128,128,128,.28); border-radius: 16px; padding: 1rem 1.1rem;
  background: rgba(128,128,128,.07); height: 100%; margin-bottom: .8rem;}
.nw-card.nw-target {border-color: #e50914; background: rgba(229,9,20,.09);}
.nw-badge {display: inline-block; font-size: .72rem; font-weight: 700; letter-spacing: .05em; padding: .12rem .55rem;
  border-radius: 999px; background: #e50914; color: #fff;}
.nw-title {font-size: 1.12rem; font-weight: 700; margin: .45rem 0 .15rem;}
.nw-sub {font-size: .84rem; opacity: .7;}
.nw-chip {display: inline-block; font-size: .74rem; padding: .1rem .55rem; border-radius: 999px; margin-right: .3rem;
  border: 1px solid; font-weight: 600;}
.nw-match {font-size: 1.8rem; font-weight: 800; line-height: 1.1; margin-top: .55rem;}
.nw-match small {font-size: .8rem; font-weight: 500; opacity: .65;}
.nw-bar {height: 7px; border-radius: 99px; background: rgba(128,128,128,.25); margin: .35rem 0 .7rem; overflow: hidden;}
.nw-bar > div {height: 100%; border-radius: 99px; background: linear-gradient(90deg, #e50914, #facc15);}
.nw-foot {font-size: .84rem; opacity: .85;}
.nw-trap {border-left: 4px solid #f43f5e; padding: .5rem .9rem; border-radius: 6px; background: rgba(244,63,94,.08); margin: .3rem 0;}
.nw-good {border-left: 4px solid #22c55e; padding: .5rem .9rem; border-radius: 6px; background: rgba(34,197,94,.08); margin: .3rem 0;}
.nw-finding {border: 1px solid rgba(128,128,128,.28); border-radius: 14px; padding: .9rem 1.1rem; margin-bottom: .7rem;
  background: rgba(128,128,128,.06);}
.nw-finding b.n {color: #e50914;}
</style>
""",
    unsafe_allow_html=True,
)


def esc(x) -> str:
    return html.escape(str(x))


def chip(genre: str) -> str:
    c = GENRE_COLORS.get(genre, MUTED)
    return f'<span class="nw-chip" style="color:{c};border-color:{c}">{esc(genre)}</span>'


def year_text(y) -> str:
    return "Year unknown" if pd.isna(y) else str(int(y))


def movie_card(row, badge: str, match: float | None = None, target: bool = False) -> str:
    match_html = ""
    if match is not None:
        match_html = (
            f'<div class="nw-match">{match:.1f}% <small>match</small></div>'
            f'<div class="nw-bar"><div style="width:{max(0, min(match, 100))}%"></div></div>'
        )
    return (
        f'<div class="nw-card{" nw-target" if target else ""}"><span class="nw-badge">{esc(badge)}</span>'
        f'<div class="nw-title">{esc(row["title"])}</div>'
        f'<div class="nw-sub">{chip(row["genre"])} {year_text(row["release_year"])}</div>'
        f"{match_html}"
        f'<div class="nw-foot">★ {row["avg_rating"]:.2f} &nbsp;·&nbsp; {int(row["vote_count"]):,} votes</div></div>'
    )


def style_axes(fig, ax, title: str, xlabel: str, ylabel: str) -> None:
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    ax.set_title(title, color=MUTED, fontsize=11, loc="left", fontweight="bold")
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color((0.5, 0.5, 0.5, 0.4))
    ax.grid(axis="y", color=(0.5, 0.5, 0.5, 0.25))
    fig.tight_layout()


def show(fig) -> None:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True, dpi=200, bbox_inches="tight")
    plt.close(fig)
    st.image(buf)


# ---------------------------------------------------------------------------
# ETL helpers
# ---------------------------------------------------------------------------
def load_movies_raw() -> list[dict]:
    return json.loads((RAW_DIR / "movies_raw.json").read_text(encoding="utf-8"))


def execute_etl(ratings_df: pd.DataFrame, on_step=None) -> dict:
    return run_etl(load_movies_raw(), ratings_df, on_step=on_step)


if not DEFAULT_DB_PATH.exists():  # first visit (e.g. fresh deploy): build the database automatically
    st.session_state["last_report"] = execute_etl(pd.read_csv(RAW_DIR / "ratings_raw.csv"))
if "last_report" not in st.session_state:
    st.session_state["last_report"] = json.loads(DEFAULT_REPORT_PATH.read_text(encoding="utf-8"))

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🎬 NextWatch")
    st.caption("Filters apply to rankings, recommendations, charts and findings.")
    genre = st.selectbox("Genre filter", GENRES)
    min_votes = st.slider(
        "Min votes (SQL `HAVING COUNT(*) >= ?`)", 1, 250, 50,
        help="Movies with fewer votes than this are hidden. Try 1 to see the low-vote trap.",
    )
    st.divider()
    st.caption("Data: data/raw (never modified) → data/cleaned/movies.db")

report = st.session_state["last_report"]
ranked = get_ranked_movies(DEFAULT_DB_PATH, genre=genre, min_votes=min_votes)
everything = get_ranked_movies(DEFAULT_DB_PATH, genre="All", min_votes=1)
unwatched = get_unwatched_movies(DEFAULT_DB_PATH)

# ---------------------------------------------------------------------------
# Header + KPIs
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="nw-hero"><h1>🎬 NextWatch</h1>'
    "<p>Messy movie catalog and rating logs in. Clean data, honest rankings, SQL insights and "
    "AI-style recommendations out.</p></div>",
    unsafe_allow_html=True,
)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Movies", report["clean_movies"])
k2.metric("Clean ratings", f"{report['clean_ratings']:,}", delta=f"-{report['raw_ratings'] - report['clean_ratings']:,} bad rows", delta_color="off")
k3.metric("Avg rating", f"{(everything['avg_rating'] * everything['vote_count']).sum() / everything['vote_count'].sum():.2f}")
k4.metric("Shown after filters", len(ranked))
k5.metric("Never rated", len(unwatched))

tab_top, tab_rec, tab_charts, tab_etl = st.tabs(
    ["🏆 Top movies", "🤖 Recommender", "📊 Charts & findings", "🧪 ETL pipeline"]
)

# ---------------------------------------------------------------------------
# Tab 1: ranking + the low-vote trap
# ---------------------------------------------------------------------------
with tab_top:
    st.subheader("Ranking trap: averages lie when votes are few")
    naive = get_ranked_movies(DEFAULT_DB_PATH, genre="All", min_votes=1).iloc[0]
    reliable_all = get_ranked_movies(DEFAULT_DB_PATH, genre="All", min_votes=50).iloc[0]
    t1, t2 = st.columns(2)
    t1.markdown(
        f'<div class="nw-trap"><b>Naive #1 (min votes = 1)</b><br>{esc(naive["title"])}: ★ {naive["avg_rating"]:.2f} '
        f'from only <b>{int(naive["vote_count"])} vote(s)</b></div>',
        unsafe_allow_html=True,
    )
    t2.markdown(
        f'<div class="nw-good"><b>Reliable #1 (min votes = 50)</b><br>{esc(reliable_all["title"])}: ★ '
        f'{reliable_all["avg_rating"]:.2f} from <b>{int(reliable_all["vote_count"])} votes</b></div>',
        unsafe_allow_html=True,
    )

    st.subheader(f"Ranked movies · {genre} · at least {min_votes} votes")
    if ranked.empty:
        st.warning("No movies match these filters. Lower **Min votes** or pick another genre.")
    else:
        st.dataframe(
            ranked[["title", "genre", "release_year", "avg_rating", "vote_count"]],
            hide_index=True,
            width="stretch",
            column_config={
                "title": "Title", "genre": "Genre",
                "release_year": st.column_config.NumberColumn("Year", format="%d"),
                "avg_rating": st.column_config.ProgressColumn("Avg rating", format="%.2f", min_value=0, max_value=5),
                "vote_count": st.column_config.NumberColumn("Votes", format="localized"),
            },
        )
    st.subheader("Unwatched catalog (LEFT JOIN, zero ratings)")
    if unwatched.empty:
        st.success("Every movie has at least one rating.")
    else:
        cols = st.columns(max(len(unwatched), 1))
        for col, (_, row) in zip(cols, unwatched.iterrows()):
            col.markdown(
                f'<div class="nw-card"><span class="nw-badge">NO RATINGS</span><div class="nw-title">{esc(row["title"])}</div>'
                f'<div class="nw-sub">{chip(row["genre"])} {year_text(row["release_year"])}</div></div>',
                unsafe_allow_html=True,
            )

# ---------------------------------------------------------------------------
# Tab 2: recommender
# ---------------------------------------------------------------------------
with tab_rec:
    st.subheader("Because you liked...")
    titles = sorted(everything["title"].tolist())
    target_title = st.selectbox("Pick a movie", titles, index=titles.index("Interstellar") if "Interstellar" in titles else 0)
    top_n = st.slider("How many recommendations", 1, 8, 4)
    target_row = everything[everything["title"] == target_title]
    pool = pd.concat([ranked, target_row]).drop_duplicates("title").reset_index(drop=True)
    recs = recommend_movies(pool, target_title, top_n=top_n)
    st.caption("Cosine similarity on each movie's 7-number genre/mood vector. Candidates respect the genre and min-votes filters.")
    st.markdown(movie_card(target_row.iloc[0], "YOUR PICK", target=True), unsafe_allow_html=True)
    if recs.empty:
        st.info("No other movies pass your filters. Lower **Min votes** in the sidebar.")
    else:
        for start in range(0, len(recs), 4):
            cols = st.columns(4)
            for i, (col, (_, row)) in enumerate(zip(cols, recs.iloc[start:start + 4].iterrows())):
                col.markdown(movie_card(row, f"#{start + i + 1}", match=row["match_pct"]), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Tab 3: 3 charts + 3 findings
# ---------------------------------------------------------------------------
with tab_charts:
    sns.set_theme(style="white")
    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("**1. Bar: average rating by genre**")
        if ranked.empty:
            st.info("No data for these filters.")
        else:
            g = ranked.assign(w=ranked["avg_rating"] * ranked["vote_count"]).groupby("genre", as_index=False).agg(
                w=("w", "sum"), votes=("vote_count", "sum"))
            g["avg_rating"] = (g["w"] / g["votes"]).round(2)
            g = g.sort_values("avg_rating", ascending=False)
            fig, ax = plt.subplots(figsize=(5, 4))
            bars = ax.bar(g["genre"], g["avg_rating"], color=[GENRE_COLORS.get(x, MUTED) for x in g["genre"]])
            ax.set_ylim(0, 5)  # honest scale: bars start at 0
            for b, v in zip(bars, g["avg_rating"]):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f}", ha="center", color=MUTED, fontsize=9)
            style_axes(fig, ax, "Vote-weighted avg rating (y starts at 0)", "Genre", "Avg rating (1-5)")
            show(fig)

    with c2:
        st.markdown("**2. Scatter: votes vs rating**")
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.scatterplot(data=everything, x="vote_count", y="avg_rating", hue="genre", palette=GENRE_COLORS,
                        s=90, alpha=0.9, ax=ax, legend=False)
        low = everything[everything["vote_count"] < 10]
        for _, r in low.iterrows():
            ax.annotate(r["title"], (r["vote_count"], r["avg_rating"]), xytext=(8, -4), textcoords="offset points",
                        color=MUTED, fontsize=8)
        ax.set_ylim(4.0, 5.1)
        style_axes(fig, ax, "Few votes = extreme averages (y zoomed 4.0-5.1)", "Number of votes", "Avg rating")
        show(fig)

    with c3:
        st.markdown("**3. Line: average rating by release year**")
        trend = get_year_trend(DEFAULT_DB_PATH)
        fig, ax = plt.subplots(figsize=(5, 4))
        ax.plot(trend["release_year"], trend["avg_rating"], color="#e50914", linewidth=2.2, marker="o")
        ax.set_ylim(4.0, 5.1)
        style_axes(fig, ax, "Avg rating by year (y zoomed 4.0-5.1)", "Release year", "Avg rating")
        show(fig)

    # ---- 3 evidence-based findings, numbers computed from the data ----
    st.subheader("Three findings")
    full = get_ranked_movies(DEFAULT_DB_PATH, "All", 1)
    reliable = get_ranked_movies(DEFAULT_DB_PATH, "All", min_votes)
    f1 = (
        f"<b class='n'>1. The ranking trap is real.</b> With min votes = 1, <b>{esc(naive['title'])}</b> ranks #1 "
        f"(★ {naive['avg_rating']:.2f}) on just <b>{int(naive['vote_count'])}</b> vote. With min votes = 50 the leader is "
        f"<b>{esc(reliable_all['title'])}</b> (★ {reliable_all['avg_rating']:.2f}, {int(reliable_all['vote_count'])} votes). "
        f"The low-vote averages are noise, not proof that those titles are better."
    )
    if reliable.empty:
        f2 = "<b class='n'>2. Genre comparison.</b> No movies pass the current Min votes setting; lower it to compare genres."
    else:
        gg = reliable.assign(w=reliable["avg_rating"] * reliable["vote_count"]).groupby("genre").agg(
            w=("w", "sum"), v=("vote_count", "sum"))
        gg["avg"] = gg["w"] / gg["v"]
        gg = gg.sort_values("avg", ascending=False)
        if len(gg) >= 2:
            hi, lo = gg.index[0], gg.index[-1]
            f2 = (
                f"<b class='n'>2. Genre gaps are small.</b> Among movies with at least {min_votes} votes, <b>{hi}</b> has the "
                f"highest vote-weighted average (★ {gg['avg'].iloc[0]:.2f}, {int(gg['v'].iloc[0])} votes) and <b>{lo}</b> the "
                f"lowest (★ {gg['avg'].iloc[-1]:.2f}), a gap of only {gg['avg'].iloc[0] - gg['avg'].iloc[-1]:.2f} points on a 5-point scale. "
                f"This is correlation in one dataset; it does not show that audiences prefer a genre."
            )
        else:
            f2 = f"<b class='n'>2. Genre comparison.</b> Only {gg.index[0]} passes the current filter; widen it to compare."
    removed = report["duplicates_removed"] + report["invalid_ratings_dropped"]
    f3 = (
        f"<b class='n'>3. Cleaning changed the data materially.</b> Of {report['raw_ratings']:,} raw ratings, "
        f"{report['duplicates_removed']} were duplicate votes and {report['invalid_ratings_dropped']} were out of range, "
        f"{removed} rows in total ({removed / report['raw_ratings'] * 100:.1f}%). Without cleaning, vote counts would be inflated "
        f"and values like -1, 0 and 10 would distort averages. No movie was deleted: all {report['clean_movies']} kept, "
        f"{report['future_years_nulled']} future year(s) set to NULL."
    )
    for f in (f1, f2, f3):
        st.markdown(f'<div class="nw-finding">{f}</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Tab 4: ETL pipeline
# ---------------------------------------------------------------------------
with tab_etl:
    st.subheader("Run the ETL pipeline")
    st.caption("Extract raw files, transform (4 cleaning rules), load into SQLite. data/raw/ is never modified.")
    uploaded = st.file_uploader("Optional: upload your own messy ratings CSV (default: data/raw/ratings_raw.csv)", type=["csv"])
    if st.button("▶ Run ETL Pipeline", type="primary"):
        previous = st.session_state.get("last_report")
        ratings_in = pd.read_csv(uploaded) if uploaded is not None else pd.read_csv(RAW_DIR / "ratings_raw.csv")
        with st.status("Running ETL pipeline...", expanded=True) as status:
            new_report = execute_etl(ratings_in, on_step=lambda m: (st.write(m), time.sleep(0.25)))
            status.update(label="ETL complete", state="complete", expanded=False)
        st.session_state["last_report"] = new_report
        if uploaded is None and previous == new_report:
            st.session_state["etl_msg"] = "Re-run gave identical results: the pipeline is repeatable (idempotent)."
        else:
            st.session_state["etl_msg"] = f"Cleaned {new_report['raw_ratings']:,} → {new_report['clean_ratings']:,} ratings."
        st.rerun()  # refresh KPIs, rankings and charts with the new database
    if "etl_msg" in st.session_state:
        st.success(st.session_state["etl_msg"])

    st.subheader("Audit log (quality_report.json)")
    a1, a2, a3, a4, a5 = st.columns(5)
    a1.metric("Raw ratings", f"{report['raw_ratings']:,}")
    a2.metric("Duplicates removed", report["duplicates_removed"])
    a3.metric("Out-of-range dropped", report["invalid_ratings_dropped"])
    a4.metric("Genres standardized", report["genres_normalized"])
    a5.metric("Future years → NULL", report["future_years_nulled"])
    if report.get("rows_accounted_for"):
        st.success(
            f"Zero silent loss: {report['clean_ratings']:,} kept + {report['duplicates_removed']} duplicates + "
            f"{report['invalid_ratings_dropped']} invalid = {report['raw_ratings']:,} raw rows."
        )
    else:
        st.error("Row counts do not add up. Some rows are unaccounted for.")

    left, right = st.columns(2)
    with left:
        st.markdown("**Genre labels: before and after**")
        raw_movies = pd.DataFrame(load_movies_raw())[["title", "genre", "release_year"]]
        clean_movies = pd.read_sql_query("SELECT title, genre, release_year FROM movies", sqlite3.connect(DEFAULT_DB_PATH))
        cmp = raw_movies.merge(clean_movies, on="title", suffixes=(" (raw)", " (clean)"))
        cmp["genre (raw)"] = cmp["genre (raw)"].map(repr)
        st.dataframe(cmp, hide_index=True, width="stretch")
    with right:
        st.markdown("**Cleaning rules applied**")
        st.markdown(
            "1. Strip, lowercase and map genres (` sci-fi `, `SciFi`, `ACTION` → canonical names)\n"
            "2. Years after 2026 become NULL; the movie is **kept**\n"
            "3. Duplicate `(user_id, movie_id)` votes: keep the latest `rated_at`\n"
            "4. Ratings outside 1.0 to 5.0 are dropped and counted"
        )
        st.json(report)
        st.download_button("Download quality_report.json", json.dumps(report, indent=2), "quality_report.json", "application/json")
