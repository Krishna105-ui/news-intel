"""Discover the sub-topics ('themes') within the coverage.

TF-IDF over headlines + summaries, clustered with K-means, with each cluster
named from its most distinctive terms. This is unsupervised, so it adapts to any
event without a predefined category list.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

import config

_BOILER = {
    "says", "say", "said", "new", "news", "report", "reports", "reported", "update",
    "updates", "live", "latest", "watch", "video", "read", "amid", "will", "could",
    "may", "set", "day", "days", "week", "year", "years", "time", "make", "makes",
}
_STOP = list(ENGLISH_STOP_WORDS.union(_BOILER))


def _clean(s: str) -> str:
    s = re.sub(r"http\S+|www\.\S+", " ", str(s).lower())
    s = re.sub(r"[^a-z\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _name_cluster(vectorizer, center, used: set) -> str:
    terms = np.array(vectorizer.get_feature_names_out())
    order = center.argsort()[::-1]
    picked = []
    for i in order:
        w = terms[i]
        if w in used or len(w) < 3:
            continue
        picked.append(w)
        used.add(w)
        if len(picked) == 2:
            break
    return " / ".join(p.title() for p in picked) if picked else "General"


def discover(df: pd.DataFrame, n_themes: int | None = None) -> pd.DataFrame:
    df = df.copy()
    docs = (df["title"].fillna("") + " " + df["summary"].fillna("")).map(_clean)
    n = len(df)
    k = n_themes or config.N_THEMES
    k = max(2, min(k, max(2, n // 8)))  # don't over-cluster small feeds

    vec = TfidfVectorizer(max_features=800, ngram_range=(1, 2), min_df=2, stop_words=_STOP)
    try:
        X = vec.fit_transform(docs)
    except ValueError:
        df["theme"] = "General"
        return df
    if X.shape[1] < k:
        df["theme"] = "General"
        return df

    km = KMeans(n_clusters=k, random_state=0, n_init=10).fit(X)
    used: set = set()
    names = [_name_cluster(vec, km.cluster_centers_[c], used) for c in range(k)]
    df["theme"] = [names[c] for c in km.labels_]
    return df
