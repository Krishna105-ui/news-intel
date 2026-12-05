"""Aggregate analytics: coverage volume over time, momentum, regional spread,
and the cross-tabs (sentiment over time, sentiment by theme, top outlets)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def volume_over_time(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["date"] = pd.to_datetime(d["published"]).dt.date
    out = d.groupby("date").size().reset_index(name="articles")
    return out.sort_values("date")


def momentum(df: pd.DataFrame, window_days: int = 3) -> dict:
    """Compare the most recent window with the preceding one (relative change)."""
    d = df.copy()
    d["ts"] = pd.to_datetime(d["published"])
    if d["ts"].dt.tz is not None:
        d["ts"] = d["ts"].dt.tz_localize(None)
    latest = d["ts"].max()
    if pd.isna(latest):
        return {"recent": 0, "prior": 0, "change_pct": 0.0}
    recent = d[d["ts"] > latest - pd.Timedelta(days=window_days)]
    prior = d[(d["ts"] <= latest - pd.Timedelta(days=window_days)) &
              (d["ts"] > latest - pd.Timedelta(days=2 * window_days))]
    r, p = len(recent), len(prior)
    change = ((r - p) / p * 100) if p else (100.0 if r else 0.0)
    return {"recent": r, "prior": p, "change_pct": float(change)}


def peak_day(df: pd.DataFrame) -> dict:
    v = volume_over_time(df)
    if v.empty:
        return {}
    top = v.loc[v["articles"].idxmax()]
    return {"date": str(top["date"]), "articles": int(top["articles"])}


def regional_spread(df_all: pd.DataFrame) -> pd.DataFrame:
    """Coverage volume per region edition (uses the full, non-deduplicated frame)."""
    out = df_all.groupby("region").size().reset_index(name="articles")
    return out.sort_values("articles", ascending=False)


def sentiment_over_time(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["date"] = pd.to_datetime(d["published"]).dt.date
    return d.groupby("date")["sentiment_score"].mean().reset_index(name="avg_sentiment").sort_values("date")


def sentiment_by_theme(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("theme").agg(
        articles=("title", "size"),
        avg_sentiment=("sentiment_score", "mean"),
    ).reset_index().sort_values("articles", ascending=False)
    return g


def theme_distribution(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("theme").size().reset_index(name="articles").sort_values("articles", ascending=False)


def top_outlets(df: pd.DataFrame, n: int = 12) -> pd.DataFrame:
    return (df.groupby("source").size().reset_index(name="articles")
            .sort_values("articles", ascending=False).head(n))


def extreme_headlines(df: pd.DataFrame, n: int = 5) -> dict:
    d = df[["title", "source", "sentiment_score", "link"]].copy()
    return {
        "most_positive": d.sort_values("sentiment_score", ascending=False).head(n).to_dict("records"),
        "most_negative": d.sort_values("sentiment_score").head(n).to_dict("records"),
    }
