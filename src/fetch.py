"""Fetch news coverage for a topic/event from the Google News RSS feed.

Google News publishes a public RSS search feed intended for consumption — no
scraping and no API key required. We query several English-language editions so
we can measure where coverage is concentrated by region (aggregate only).
"""
from __future__ import annotations

import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import feedparser
import pandas as pd

import config

_UA = "Mozilla/5.0 (compatible; NewsIntel/1.0; +https://example.local)"


def _url(query: str, edition: tuple[str, str, str]) -> str:
    hl, gl, ceid = edition
    q = urllib.parse.quote(query)
    return f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"


def _get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _clean_title(title: str, source: str | None) -> str:
    """Google News titles look like 'Headline - Outlet'; drop the trailing outlet."""
    if source and title.endswith(f" - {source}"):
        return title[: -(len(source) + 3)].strip()
    return re.sub(r"\s-\s[^-]+$", "", title).strip() if " - " in title else title.strip()


def _parse_dt(entry) -> datetime:
    if getattr(entry, "published_parsed", None):
        return datetime.fromtimestamp(time.mktime(entry.published_parsed), tz=timezone.utc)
    return datetime.now(timezone.utc)


def fetch_edition(query: str, region: str, edition: tuple) -> list[dict]:
    feed = feedparser.parse(_get(_url(query, edition)))
    out = []
    for e in feed.entries[: config.MAX_PER_EDITION]:
        source = (e.get("source") or {}).get("title") if e.get("source") else None
        summary = re.sub(r"<[^>]+>", " ", e.get("summary", "")).strip()
        out.append({
            "title": _clean_title(e.get("title", ""), source),
            "source": source or "Unknown",
            "published": _parse_dt(e),
            "link": e.get("link", ""),
            "summary": summary,
            "region": region,
        })
    return out


def fetch_all(query: str, refresh: bool = False) -> pd.DataFrame:
    os.makedirs(config.CACHE_DIR, exist_ok=True)
    safe = re.sub(r"[^a-z0-9]+", "_", query.lower()).strip("_")
    cache = os.path.join(config.CACHE_DIR, f"{safe}.parquet")
    if os.path.exists(cache) and not refresh:
        return pd.read_parquet(cache)

    rows: list[dict] = []
    for region, edition in config.EDITIONS.items():
        try:
            rows.extend(fetch_edition(query, region, edition))
        except Exception as exc:  # one bad edition shouldn't kill the run
            print(f"  ! {region} edition failed: {exc}")
    if not rows:
        raise RuntimeError("No articles returned. Check your query or internet connection.")

    df = pd.DataFrame(rows)
    # An article can surface in several editions: keep every region row for the
    # regional tally, but de-duplicate to unique articles for all other analysis.
    df["dedup_key"] = df["title"].str.lower().str.strip()
    df = df.sort_values("published")
    df.to_parquet(cache, index=False)
    return df


def unique_articles(df: pd.DataFrame) -> pd.DataFrame:
    """One row per distinct article (first region that surfaced it)."""
    return df.sort_values("published").drop_duplicates("dedup_key", keep="first").reset_index(drop=True)
