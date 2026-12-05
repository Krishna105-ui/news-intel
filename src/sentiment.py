"""Sentiment / tone analysis of news coverage.

Uses VADER (a lexicon + rule-based analyzer) on the headline plus summary. VADER
needs no training or downloads and is fast and deterministic, which makes it a
reliable default. Headline sentiment is inherently approximate — straight news is
often written neutrally — so treat tone as a directional signal, not a verdict.
"""
from __future__ import annotations

import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_AN = SentimentIntensityAnalyzer()

POS, NEG = 0.05, -0.05


def _label(compound: float) -> str:
    if compound >= POS:
        return "Positive"
    if compound <= NEG:
        return "Negative"
    return "Neutral"


def add_sentiment(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    text = (df["title"].fillna("") + ". " + df["summary"].fillna("")).str.strip()
    df["sentiment_score"] = text.apply(lambda t: _AN.polarity_scores(t)["compound"])
    df["sentiment"] = df["sentiment_score"].apply(_label)
    return df


def summary(df: pd.DataFrame) -> dict:
    n = len(df)
    counts = df["sentiment"].value_counts().to_dict()
    return {
        "n": n,
        "avg_score": float(df["sentiment_score"].mean()) if n else 0.0,
        "pct_positive": 100 * counts.get("Positive", 0) / n if n else 0,
        "pct_neutral": 100 * counts.get("Neutral", 0) / n if n else 0,
        "pct_negative": 100 * counts.get("Negative", 0) / n if n else 0,
    }
