import sys
from pathlib import Path

import pandas as pd
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

import analyze  # noqa: E402
import pipeline  # noqa: E402
import sentiment  # noqa: E402


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # pipeline writes ./artifacts relative to cwd
    return tmp_path


def test_sentiment_labels():
    assert sentiment._label(0.5) == "Positive"
    assert sentiment._label(-0.5) == "Negative"
    assert sentiment._label(0.0) == "Neutral"


def test_momentum_with_no_prior_window():
    df = pd.DataFrame({"published": pd.to_datetime(["2026-01-10"] * 3)})
    assert analyze.momentum(df) == {"recent": 3, "prior": 0, "change_pct": 100.0}


def test_demo_pipeline_writes_artifacts(workdir):
    meta = pipeline.run("", demo=True)
    assert meta["n_articles"] > 50
    assert (workdir / "artifacts" / "summary.json").exists()
    s = meta["sentiment"]
    assert s["pct_positive"] + s["pct_neutral"] + s["pct_negative"] == pytest.approx(100)


def test_dashboard_first_launch_and_new_analysis(workdir):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(SRC / "app.py"), default_timeout=120).run()
    assert not at.exception, at.exception  # first launch auto-builds the demo
    assert (workdir / "artifacts" / "articles.parquet").exists()

    # Empty topic without demo is refused, not crashed.
    at.sidebar.button[0].click().run()
    assert any("Enter a topic" in w.value for w in at.sidebar.warning)

    at.sidebar.toggle[0].set_value(True)
    at.sidebar.button[0].click().run()
    assert not at.exception, at.exception
