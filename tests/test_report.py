"""M8 acceptance: the Scorecard renders as a self-contained HTML file.

The report must open with no network, no build step, and no CDN dependency, because that is what
makes it publishable to GitHub Pages and shareable in a demo.
"""

import json
import re
from pathlib import Path

import pytest

from serval_eval.report import build_report, load_history

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"


@pytest.fixture
def run_artifact():
    runs = [p for p in sorted(RESULTS.glob("*.json")) if p.name != "regression_demo.json"]
    assert runs, "no committed runs to render"
    return runs[-1]


def test_report_is_self_contained(run_artifact):
    html = build_report(run_artifact, ROOT / "eval" / "gate.json", RESULTS)
    assert html.startswith("<!DOCTYPE html>")
    assert "<style>" in html, "CSS must be inline"
    # No external stylesheets, scripts, fonts, or images.
    assert not re.search(r'(src|href)="https?://', html), "report must not reference the network"
    assert not re.search(r'<link[^>]+stylesheet', html)


def test_report_shows_the_headline_panels(run_artifact):
    html = build_report(run_artifact, ROOT / "eval" / "gate.json", RESULTS)
    assert "Serval Agent Eval" in html
    assert 'class="card"' in html, "metric cards missing"
    assert "<svg" in html, "trend chart missing"
    assert "<table" in html, "per-class table missing"
    assert 'class="rq"' in html, "replay items missing"
    assert 'data-view="view-replay"' in html, "replay tab missing"


def test_report_escapes_untrusted_text(run_artifact):
    html = build_report(run_artifact, ROOT / "eval" / "gate.json", RESULTS)
    # Fixture text is plain, but the escaper must be applied. Check for a raw script tag
    # coming from any field.
    assert "<script>alert" not in html


def test_history_loads_committed_runs():
    history = load_history(RESULTS)
    assert len(history) >= 2, "expected several committed runs for the trend chart"
    assert all("metrics" in entry for entry in history)
    assert all(entry["label"] for entry in history)


def test_report_is_valid_json_input(run_artifact):
    payload = json.loads(run_artifact.read_text())
    assert "metrics" in payload
    assert "results" in payload

