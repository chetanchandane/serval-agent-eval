"""Console entry point: `uv run serval-eval <command>`.

Commands:
  run         run the fixture suite (mock) and write a scored artifact
  gate        apply the gate to the newest artifact (or a given path)
  regression  run the broken-skill demo and show the gate failing
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_fixtures():
    from .fixtures import load_fixtures

    return load_fixtures()


def cmd_run() -> int:
    from .mock_transport import MockTransport
    from .runner import run_suite
    from .scorers.metrics import compute_metrics

    fixtures = _load_fixtures()
    run = run_suite(MockTransport(fixtures), fixtures, run_id="mock")
    digest = run.content_hash()
    payload = run.to_dict()
    payload["content_hash"] = digest
    metrics = compute_metrics(run, fixtures).to_dict()
    payload["metrics"] = metrics
    out = ROOT / "eval" / "results" / f"{date.today().isoformat()}_{digest[:8]}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")
    _print(metrics)
    return 0


def cmd_regression() -> int:
    from .gate import apply_gate, load_gate
    from .mock_transport import MockTransport
    from .runner import run_suite
    from .scorers.metrics import compute_metrics

    fixtures = _load_fixtures()
    gate = load_gate(ROOT / "eval" / "gate.json")
    baseline = json.loads(
        (ROOT / "eval" / "results" / gate["baseline"]).read_text(encoding="utf-8")
    )["metrics"]
    run = run_suite(MockTransport(fixtures, broken=True), fixtures, run_id="mock-broken")
    metrics = compute_metrics(run, fixtures).to_dict()
    passed, problems = apply_gate(metrics, baseline, gate)
    print(f"broken run citation_validity={metrics['citation_validity_rate']:.2%} "
          f"(baseline {baseline['citation_validity_rate']:.2%})")
    print("GATE PASS" if passed else "GATE FAIL")
    for p in problems:
        print("  -", p)
    return 0


def cmd_gate(argv: list[str]) -> int:
    from .gate import main as gate_main

    return gate_main(["gate", *argv])


def _print(m: dict) -> None:
    print(
        f"  citation_validity={m['citation_validity_rate']:.2%}  "
        f"answerable={m['answerable_pass_rate']:.2%}  "
        f"action={m['action_correctness_rate']:.2%}  "
        f"abstain_precision={m['abstain_precision']:.2%}  "
        f"escalation={m['escalation_rate']:.2%}  failures={len(m['failures'])}"
    )


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "run"
    if cmd == "run":
        return cmd_run()
    if cmd == "gate":
        return cmd_gate(argv[1:])
    if cmd == "regression":
        return cmd_regression()
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2

