"""News Event & Coverage Intelligence — interactive dashboard.

Run:  streamlit run app.py
Reads artifacts produced by pipeline.py.
"""
from __future__ import annotations

import json
import os

import altair as alt
import pandas as pd
import streamlit as st

import analyze
import pipeline

ART = "artifacts"
POS_C, NEU_C, NEG_C = "#2E9E5B", "#9AA0A6", "#D1495B"

st.set_page_config(page_title="News Coverage Intelligence", page_icon="📰", layout="wide")


@st.cache_data
def load():
    art = pd.read_parquet(os.path.join(ART, "articles.parquet"))
    allr = pd.read_parquet(os.path.join(ART, "articles_all.parquet"))
    with open(os.path.join(ART, "summary.json"), encoding="utf-8") as f:
        meta = json.load(f)
    art["published"] = pd.to_datetime(art["published"])
    return art, allr, meta


def run_analysis(query: str, demo: bool):
    with st.spinner("Fetching and analysing coverage…"):
        pipeline.run(query, refresh=True, demo=demo)
    load.clear()


with st.sidebar:
    st.header("New analysis")
    with st.form("analyse"):
        query = st.text_input("Event or topic", placeholder="e.g. climate summit")
        demo = st.toggle("Use offline demo data", help="No internet needed")
        submitted = st.form_submit_button("Analyse coverage", type="primary")
    if submitted:
        if not query.strip() and not demo:
            st.warning("Enter a topic, or switch on demo data.")
        else:
            try:
                run_analysis(query.strip(), demo)
            except Exception as exc:
                st.error(f"Analysis failed: {exc}\n\nCheck your internet connection, "
                         "or try the offline demo.")
            else:
                st.rerun()
    st.caption("Source: Google News RSS (public feed, no API key). "
               "Aggregate coverage only, no individuals are tracked.")

if not os.path.exists(os.path.join(ART, "articles.parquet")):
    run_analysis("", demo=True)  # first launch: show the offline demo, not an empty screen

art, allr, meta = load()

st.title("📰 News Event & Coverage Intelligence")
st.caption(f"Topic: **{meta['query']}**  ·  {meta['n_articles']} articles  ·  "
           f"{meta['n_regions']} regions  ·  {meta['date_range'][0][:10]} → {meta['date_range'][1][:10]}")

tab_sent, tab_theme, tab_time, tab_region, tab_articles = st.tabs(
    ["🎭 Sentiment & Tone", "🧩 Themes", "📈 Timeline & Momentum", "🌍 Regional Spread", "🗞️ Articles"])

# ---------------- SENTIMENT (priority 1) ----------------
with tab_sent:
    s = meta["sentiment"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall tone", f"{s['avg_score']:+.2f}",
              "positive" if s["avg_score"] > 0.05 else "negative" if s["avg_score"] < -0.05 else "neutral")
    c2.metric("Positive", f"{s['pct_positive']:.0f}%")
    c3.metric("Neutral", f"{s['pct_neutral']:.0f}%")
    c4.metric("Negative", f"{s['pct_negative']:.0f}%")

    left, right = st.columns([1, 2])
    with left:
        dist = art["sentiment"].value_counts().reindex(["Positive", "Neutral", "Negative"]).fillna(0).reset_index()
        dist.columns = ["sentiment", "count"]
        st.altair_chart(alt.Chart(dist).mark_arc(innerRadius=60).encode(
            theta="count:Q",
            color=alt.Color("sentiment:N", scale=alt.Scale(
                domain=["Positive", "Neutral", "Negative"], range=[POS_C, NEU_C, NEG_C]), legend=None),
            tooltip=["sentiment", "count"]).properties(height=260, title="Tone distribution"),
            width="stretch")
    with right:
        sot = analyze.sentiment_over_time(art)
        st.altair_chart(alt.Chart(sot).mark_area(line=True, opacity=0.3, color=POS_C).encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("avg_sentiment:Q", title="Avg tone (−1 to +1)"),
            tooltip=["date:T", alt.Tooltip("avg_sentiment:Q", format="+.2f")])
            .properties(height=260, title="How tone shifted over time"), width="stretch")

    ex = analyze.extreme_headlines(art)
    p, n = st.columns(2)
    with p:
        st.subheader("Most positive coverage")
        for r in ex["most_positive"]:
            st.markdown(f"**+{r['sentiment_score']:.2f}** · {r['title']}  \n*{r['source']}*")
    with n:
        st.subheader("Most negative coverage")
        for r in ex["most_negative"]:
            st.markdown(f"**{r['sentiment_score']:.2f}** · {r['title']}  \n*{r['source']}*")
    st.info("Headline sentiment is a directional signal — straight news is often written neutrally. "
            "Read tone as a trend, not a precise verdict.")

# ---------------- THEMES (priority 2) ----------------
with tab_theme:
    st.subheader("What the coverage is about")
    dist = analyze.theme_distribution(art)
    st.altair_chart(alt.Chart(dist).mark_bar(color="#2E75B6").encode(
        x=alt.X("articles:Q", title="Articles"),
        y=alt.Y("theme:N", sort="-x", title=None),
        tooltip=["theme", "articles"]).properties(height=40 + 34 * len(dist)),
        width="stretch")

    st.subheader("Tone by theme — which angles are positive vs negative")
    sbt = analyze.sentiment_by_theme(art)
    st.altair_chart(alt.Chart(sbt).mark_bar().encode(
        x=alt.X("avg_sentiment:Q", title="Avg tone"),
        y=alt.Y("theme:N", sort="-x", title=None),
        color=alt.condition(alt.datum.avg_sentiment > 0, alt.value(POS_C), alt.value(NEG_C)),
        tooltip=["theme", alt.Tooltip("avg_sentiment:Q", format="+.2f"), "articles"])
        .properties(height=40 + 34 * len(sbt)), width="stretch")

# ---------------- TIMELINE & MOMENTUM (priority 3) ----------------
with tab_time:
    m = meta["momentum"]
    peak = meta.get("peak_day", {})
    c1, c2, c3 = st.columns(3)
    c1.metric("Recent-window articles", m["recent"], f"{m['change_pct']:+.0f}% vs prior")
    c2.metric("Prior-window articles", m["prior"])
    if peak:
        c3.metric("Busiest day", peak.get("date", "—"), f"{peak.get('articles', 0)} articles")

    vol = analyze.volume_over_time(art)
    st.altair_chart(alt.Chart(vol).mark_bar(color="#1F4E79").encode(
        x=alt.X("date:T", title="Date"),
        y=alt.Y("articles:Q", title="Articles / day"),
        tooltip=["date:T", "articles"]).properties(height=320, title="Coverage volume over time"),
        width="stretch")
    st.caption("Momentum compares the most recent 3 days of coverage with the 3 days before it.")

# ---------------- REGIONAL (priority 4) ----------------
with tab_region:
    st.subheader("Where the coverage is concentrated")
    st.caption("Volume of coverage surfaced by each country's Google News edition — an aggregate "
               "measure of regional interest. This reflects *where the story is being reported*, "
               "not the location of any person.")
    reg = analyze.regional_spread(allr)
    st.altair_chart(alt.Chart(reg).mark_bar(color="#2E75B6").encode(
        x=alt.X("articles:Q", title="Articles surfaced"),
        y=alt.Y("region:N", sort="-x", title=None),
        tooltip=["region", "articles"]).properties(height=40 + 36 * len(reg)),
        width="stretch")

# ---------------- ARTICLES ----------------
with tab_articles:
    st.subheader("Browse the coverage")
    themes = ["(all)"] + sorted(art["theme"].unique())
    sents = ["(all)", "Positive", "Neutral", "Negative"]
    f1, f2 = st.columns(2)
    tsel = f1.selectbox("Theme", themes)
    ssel = f2.selectbox("Tone", sents)
    view = art.copy()
    if tsel != "(all)":
        view = view[view["theme"] == tsel]
    if ssel != "(all)":
        view = view[view["sentiment"] == ssel]
    view = view.sort_values("published", ascending=False)
    st.write(f"{len(view)} articles")
    st.dataframe(
        view[["published", "title", "source", "theme", "sentiment", "sentiment_score", "link"]],
        width="stretch", hide_index=True,
        column_config={
            "published": st.column_config.DatetimeColumn("Published", format="YYYY-MM-DD HH:mm"),
            "sentiment_score": st.column_config.NumberColumn("Score", format="%.2f"),
            "link": st.column_config.LinkColumn("Link"),
        })
