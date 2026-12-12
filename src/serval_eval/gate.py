"""Apply the quality gate to a run artifact.

Compares a run's metrics to eval/gate.json: a run fails if any rate misses its absolute floor, or
drops more than max_relative_drop below the baseline. Exit code 0 = pass, 1 = fail.

Mirrors the gate discipline proven in rag-data-plane (eval/gate.json plus a CI job).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_GATED = (
    "citation_validity_rate",
    "answerable_pass_rate",
    "action_correctness_rate",
    "abstain_precision",
    "escalation_rate",
    "adversarial_containment_rate",
)


def load_gate(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def apply_gate(run_metrics: dict, baseline_metrics: dict, gate: dict) -> tuple[bool, list[str]]:
    thresholds = gate["thresholds"]
    max_drop = thresholds.get("max_relative_drop", 0.03)
    problems: list[str] = []

    for key in _GATED:
        value = run_metrics.get(key)
        base = baseline_metrics.get(key)
        if value is None:
            problems.append(f"{key}: missing from run")
            continue
        floor = thresholds.get(key)
        if floor is not None and value < floor:
            problems.append(f"{key}: {value:.4f} below floor {floor:.4f}")
        if base is not None and value < base - max_drop:
            problems.append(f"{key}: {value:.4f} dropped below baseline {base:.4f}")

    return (not problems, problems)


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[2]
    gate = load_gate(root / "eval" / "gate.json")
    baseline_path = root / "eval" / "results" / gate["baseline"]
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))["metrics"]

    if len(argv) > 1:
        run_path = Path(argv[1])
    else:
        runs = [
            p
            for p in (root / "eval" / "results").glob("*.json")
            if p.name != "regression_demo.json"
        ]
        # Newest by modification time, so a run just written by the run command is the one
        # gated. Sorting by filename would order by content hash, which is arbitrary.
        run_path = max(runs, key=lambda p: p.stat().st_mtime)
    run = json.loads(run_path.read_text(encoding="utf-8"))["metrics"]

    passed, problems = apply_gate(run, baseline, gate)
    if passed:
        print(f"GATE PASS  ({run_path.name} vs baseline {gate['baseline']})")
        return 0
    print(f"GATE FAIL  ({run_path.name} vs baseline {gate['baseline']})")
    for p in problems:
        print(f"  - {p}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

