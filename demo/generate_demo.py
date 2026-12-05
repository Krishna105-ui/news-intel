"""Generate a realistic synthetic news dataset so the tool can run fully offline
(for testing and demos) without hitting the live Google News feed."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

REGIONS = ["United States", "United Kingdom", "India", "Australia", "Canada", "Singapore"]
OUTLETS = ["The Herald", "Global Times", "Daily Wire", "Tech Chronicle", "The Standard",
           "Morning Post", "National Review", "The Ledger", "Wire Report", "City Press"]

# (theme templates, tone bias)  — tone bias shifts the sampled sentiment wording
THEMES = {
    "trade": (["{c} and partners sign major trade deal at summit",
               "Summit unlocks new trade corridor for {c}",
               "Businesses cheer trade agreements reached at summit"], +0.4),
    "security": (["Security tightened as summit opens in {c}",
                  "Leaders clash over defense pact at summit",
                  "Concerns raised over security arrangements at summit"], -0.3),
    "economy": (["Summit boosts investment outlook for {c} economy",
                 "Markets rally on optimistic summit economic pledges",
                 "Economists warn summit promises may fall short"], +0.1),
    "protests": (["Protesters gather outside summit venue in {c}",
                  "Demonstrations disrupt summit proceedings",
                  "Police criticized over handling of summit protests"], -0.6),
    "technology": (["Summit showcases breakthrough AI collaboration",
                    "Tech leaders unveil ambitious summit initiative",
                    "New technology partnership announced at summit"], +0.5),
    "climate": (["Climate commitments dominate summit agenda",
                 "Activists say summit climate pledges are inadequate",
                 "Summit reaches landmark climate funding accord"], -0.1),
}


_ANGLES = ["", "", ", officials say", ", sources confirm", " as talks continue",
           " ahead of key vote", " despite objections", " in landmark move",
           " on day two", " amid tight schedule", " as delegates arrive",
           " following late-night talks", " in surprise announcement"]


def generate(n: int = 200, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    start = datetime.now(timezone.utc) - timedelta(days=12)
    # coverage volume peaks mid-event
    day_weights = np.array([1, 1, 2, 3, 6, 9, 12, 8, 5, 3, 2, 1], dtype=float)
    day_weights /= day_weights.sum()

    rows = []
    theme_keys = list(THEMES.keys())
    for _ in range(n):
        theme = rng.choice(theme_keys, p=[0.2, 0.15, 0.2, 0.15, 0.15, 0.15])
        templates, bias = THEMES[theme]
        country = rng.choice(["the US", "the UK", "India", "Australia", "Canada"])
        title = rng.choice(templates).format(c=country) + rng.choice(_ANGLES)
        day = rng.choice(len(day_weights), p=day_weights)
        ts = start + timedelta(days=int(day), hours=int(rng.integers(0, 24)),
                               minutes=int(rng.integers(0, 60)))
        rows.append({
            "title": title,
            "source": rng.choice(OUTLETS),
            "published": ts,
            "link": "https://news.example.local/article",
            "summary": f"Coverage of the summit focusing on {theme}. " + title + ".",
            "region": rng.choice(REGIONS, p=[0.3, 0.2, 0.2, 0.12, 0.1, 0.08]),
        })
    df = pd.DataFrame(rows).sort_values("published").reset_index(drop=True)
    df["dedup_key"] = df["title"].str.lower().str.strip()
    return df


if __name__ == "__main__":
    print(generate().head())
