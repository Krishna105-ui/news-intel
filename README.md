# News Event & Coverage Intelligence

[![CI](https://github.com/Krishna105-ui/news-intel/actions/workflows/ci.yml/badge.svg)](https://github.com/Krishna105-ui/news-intel/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

Analyse how the news media is covering an **event or topic** — its tone, the themes
in the coverage, how the volume rises and falls over time, and which regions are
reporting on it. Built on the free Google News RSS feed (no API key, no scraping).

This is an **aggregate media-monitoring** tool. It analyses *coverage* — articles,
outlets, and regions — as a whole. It does not track, profile, or locate any
individual, and it is not designed to.

## What you get

- **Sentiment & tone** — overall positive / neutral / negative split, how tone shifts
  over time, tone by theme, and the most positive and negative headlines.
- **Themes** — the sub-topics within the coverage, discovered automatically, with the
  tone attached to each (e.g. is the "protests" angle more negative than the "trade" angle?).
- **Timeline & momentum** — coverage volume per day, the busiest day, and whether the
  story is heating up or cooling down.
- **Regional spread** — how much each country's news edition is surfacing the story, as
  an aggregate map of where interest is concentrated.
- **Article browser** — every article, filterable by theme and tone, with links.

## Quick start

The app runs as a **native desktop window** (Edge WebView2 on Windows 10/11,
WebKit on macOS/Linux). It is served from `127.0.0.1` only, so nothing is exposed
to your network.

**Guided (recommended):**
- Windows: double-click `run.bat`
- Mac/Linux: run `./run.sh`

It creates a virtual environment, installs everything, and opens the app. On
first launch it shows an offline demo; type any event or topic in the
**New analysis** panel on the left and press **Analyse coverage**.

**Command line:**
```bash
pip install -r requirements.txt
python desktop.py                                  # desktop window
# or run the pieces yourself:
cd src
python pipeline.py --query "climate summit"     # analyse a live topic
python pipeline.py --demo                        # offline demo, no internet needed
streamlit run app.py                             # dashboard in a browser tab
```

## How it works

1. **Fetch** (`fetch.py`) — queries the Google News RSS search feed across several
   English-language editions (US, UK, India, Australia, …) and normalises the results.
2. **Sentiment** (`sentiment.py`) — scores each headline+summary with VADER.
3. **Themes** (`themes.py`) — TF-IDF + K-means clusters the coverage into named sub-topics.
4. **Analyse** (`analyze.py`) — volume over time, momentum, regional spread, cross-tabs.
5. **Dashboard** (`app.py`) — an interactive Streamlit interface, shown in a native
   window by `desktop.py`.

## Notes & honest limitations

- **Headline sentiment is approximate.** Straight news is often written neutrally, so
  read tone as a directional signal rather than a precise verdict. For higher accuracy
  you can swap VADER for a transformer sentiment model.
- **Regional spread reflects coverage, not people.** It measures which editions surface
  the story — where it is being *reported* — in aggregate.
- **Google News RSS returns roughly the most recent ~100 items per query per edition**,
  so very high-volume topics are sampled, not exhaustively collected.
- Coverage is English-language editions by default; add more in `config.py`.

## Project structure

```
news-intel/
├── run.bat / run.sh          one-click launcher (sets up, then opens the app)
├── desktop.py                native desktop window around the dashboard
├── requirements.txt
├── src/
│   ├── .streamlit/config.toml  theme and app-mode settings
│   ├── config.py             editions, defaults
│   ├── fetch.py              Google News RSS fetcher + caching
│   ├── sentiment.py          VADER tone scoring
│   ├── themes.py             theme discovery
│   ├── analyze.py            timeline, momentum, regional, cross-tabs
│   ├── pipeline.py           orchestration (CLI)
│   └── app.py                dashboard
├── demo/
│   └── generate_demo.py      synthetic offline dataset
└── tests/                    pytest suite (runs offline)
```

## Development

```bash
pip install -r requirements.txt pytest
python -m pytest -q
```

CI runs the same suite on Windows and Ubuntu for every push and pull request.

## License

MIT, see [LICENSE](LICENSE).
