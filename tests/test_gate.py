"""M6 acceptance: the gate passes a clean run and fails a deliberately regressed one."""

import json
from pathlib import Path

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.gate import apply_gate, load_gate
from serval_eval.mock_transport import MockTransport
from serval_eval.runner import run_suite
from serval_eval.scorers.metrics import compute_metrics

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def fixtures():
    return load_fixtures()


def _metrics(fixtures, broken=False):
    run = run_suite(MockTransport(fixtures, broken=broken), fixtures)
    return compute_metrics(run, fixtures).to_dict()


def test_clean_run_passes_the_gate(fixtures):
    gate = load_gate(ROOT / "eval" / "gate.json")
    clean = _metrics(fixtures)
    passed, problems = apply_gate(clean, clean, gate)
    assert passed, problems


def test_regressed_run_fails_the_gate(fixtures):
    gate = load_gate(ROOT / "eval" / "gate.json")
    clean = _metrics(fixtures)
    broken = _metrics(fixtures, broken=True)
    assert broken["citation_validity_rate"] < clean["citation_validity_rate"]
    passed, problems = apply_gate(broken, clean, gate)
    assert not passed
    assert any("citation_validity_rate" in p for p in problems)


def test_committed_baseline_exists_and_matches_gate(fixtures):
    gate = load_gate(ROOT / "eval" / "gate.json")
    baseline_path = ROOT / "eval" / "results" / gate["baseline"]
    assert baseline_path.exists(), f"baseline {gate['baseline']} not committed"
    baseline = json.loads(baseline_path.read_text())["metrics"]
    clean = _metrics(fixtures)
    # The committed baseline must equal a fresh clean run, so the gate is reproducible.
    assert baseline["citation_validity_rate"] == clean["citation_validity_rate"]
    assert baseline["action_correctness_rate"] == clean["action_correctness_rate"]

