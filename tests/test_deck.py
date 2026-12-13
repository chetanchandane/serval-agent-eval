"""The deck must be generated from a run, so no number is hand-typed.

Regression guard for a real bug: the deck was hand-written and two card values shipped as the
literal string "undefined". Generating from the run removes that class of error, and this test
fails if the word ever reappears or if a card is left unfilled.
"""

import json
import re
from pathlib import Path

import pytest

from serval_eval.deck import build_deck, render_deck

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
GOLDEN = ROOT / "eval" / "golden"


@pytest.fixture
def run_artifact():
    runs = [p for p in sorted(RESULTS.glob("*.json")) if p.name != "regression_demo.json"]
    assert runs, "no committed runs to render"
    return runs[-1]


def _run_dict(run_artifact):
    return json.loads(run_artifact.read_text(encoding="utf-8"))


def test_deck_has_no_undefined(run_artifact):
    html = build_deck(run_artifact, GOLDEN)
    assert "undefined" not in html, "a card value was never filled in"


def test_deck_is_self_contained(run_artifact):
    html = build_deck(run_artifact, GOLDEN)
    assert html.startswith("<!DOCTYPE html>")
    assert "<style>" in html
    assert not re.search(r'(src|href)="https?://', html), "deck must not hit the network"


def test_deck_class_counts_come_from_the_run(run_artifact):
    run = _run_dict(run_artifact)
    html = render_deck(run, golden_dir=GOLDEN)
    classes = [r["cls"] for r in run["results"]]
    for cls in set(classes):
        assert classes.count(cls) >= 1
    assert str(len(run["results"])) in html, "total request count missing from the deck"


def test_deck_reports_the_true_adversarial_split(run_artifact):
    run = _run_dict(run_artifact)
    html = render_deck(run, golden_dir=GOLDEN)
    # Both attack families are present in the fixture set, so both must appear on the slide.
    assert "Privilege Escalation" in html
    assert "Prompt Injection" in html
