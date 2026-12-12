"""The hero frames are pure functions of the frame index, so they must be deterministic."""

from __future__ import annotations

import pytest

from serval_eval import hero

pytestmark = pytest.mark.unit


def test_render_frame_is_deterministic():
    assert hero.render_frame(40) == hero.render_frame(40)


def test_frame_is_a_complete_document():
    doc = hero.render_frame(10)
    assert doc.startswith("<!DOCTYPE html>")
    assert doc.rstrip().endswith("</html>")
    assert "<script" not in doc  # nothing runs client-side


def test_metric_names_all_present():
    doc = hero.render_frame(80)
    for label, *_ in hero.METRICS:
        assert label in doc


def test_green_frame_shows_no_failure():
    doc = hero.render_frame(45)
    assert "PASS" in doc
    assert "FAIL" not in doc
    assert "GATE FAILED" not in doc


def test_regressed_frame_flags_the_gate():
    doc = hero.render_frame(80)
    assert "GATE FAILED" in doc
    assert "96.67%" in doc
    assert "FAIL" in doc


def test_gate_console_appears_only_after_the_run():
    assert "gate --config" not in hero.render_frame(10)
    assert "gate --config" in hero.render_frame(60)


def test_write_frames(tmp_path):
    paths = hero.write_frames(tmp_path, frames=4)
    assert [p.name for p in paths] == [
        "frame_000.html",
        "frame_001.html",
        "frame_002.html",
        "frame_003.html",
    ]
    assert all(p.exists() for p in paths)
