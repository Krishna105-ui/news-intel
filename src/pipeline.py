"""Orchestrate the full analysis: fetch (or demo) -> sentiment -> themes ->
aggregate analytics -> save artifacts for the dashboard."""
from __future__ import annotations

import argparse
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "demo"))

import analyze
import config
import fetch
import sentiment
import themes


def run(query: str, refresh: bool = False, demo: bool = False) -> dict:
    if demo:
        from generate_demo import generate
        print("Using synthetic demo data (offline).")
        df_all = generate()
        query = query or "Global Tech Summit (demo)"
    else:
        print(f"Fetching Google News coverage for: {query!r}")
        df_all = fetch.fetch_all(query, refresh=refresh)

    articles = fetch.unique_articles(df_all)
    print(f"  {len(articles)} unique articles across {df_all['region'].nunique()} regions")

    articles = sentiment.add_sentiment(articles)
    articles = themes.discover(articles)

    os.makedirs(config.ARTIFACT_DIR, exist_ok=True)
    articles.to_parquet(os.path.join(config.ARTIFACT_DIR, "articles.parquet"), index=False)
    df_all.to_parquet(os.path.join(config.ARTIFACT_DIR, "articles_all.parquet"), index=False)

    sent = sentiment.summary(articles)
    mom = analyze.momentum(articles)
    meta = {
        "query": query,
        "n_articles": int(len(articles)),
        "n_regions": int(df_all["region"].nunique()),
        "date_range": [str(articles["published"].min()), str(articles["published"].max())],
        "sentiment": sent,
        "momentum": mom,
        "peak_day": analyze.peak_day(articles),
        "themes": analyze.theme_distribution(articles).to_dict("records"),
    }
    with open(os.path.join(config.ARTIFACT_DIR, "summary.json"), "w") as f:
        json.dump(meta, f, indent=2, default=str)

    print(f"  Tone: {sent['pct_positive']:.0f}% pos / {sent['pct_neutral']:.0f}% neu / "
          f"{sent['pct_negative']:.0f}% neg  |  avg score {sent['avg_score']:+.2f}")
    print(f"  Momentum: {mom['change_pct']:+.0f}% vs previous window")
    print(f"  Themes: {', '.join(t['theme'] for t in meta['themes'])}")
    print(f"Artifacts saved to ./{config.ARTIFACT_DIR}")
    return meta


def main():
    ap = argparse.ArgumentParser(description="News Event & Coverage Intelligence")
    ap.add_argument("--query", "-q", default=config.DEFAULT_QUERY, help="event/topic to analyse")
    ap.add_argument("--refresh", action="store_true", help="ignore cache, re-fetch")
    ap.add_argument("--demo", action="store_true", help="use offline synthetic data")
    a = ap.parse_args()
    run(a.query, refresh=a.refresh, demo=a.demo)


if __name__ == "__main__":
    main()
