"""Generate a scored run artifact from the fixture suite (mock transport).

Usage:
    uv run python scripts/run_eval.py            # writes eval/results/<date>_<hash>.json

No network, no credentials. Determinstic scoring from M3; the LLM judge is layered on in M5.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from serval_eval.fixtures import load_fixtures  # noqa: E402
from serval_eval.mock_transport import MockTransport  # noqa: E402
from serval_eval.runner import run_suite  # noqa: E402
from serval_eval.scorers.metrics import compute_metrics  # noqa: E402


def main() -> int:
    fixtures = load_fixtures()
    run = run_suite(MockTransport(fixtures), fixtures, run_id="mock")
    digest = run.content_hash()
    metrics = compute_metrics(run, fixtures)

    payload = run.to_dict()
    payload["content_hash"] = digest
    payload["metrics"] = metrics.to_dict()

    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{date.today().isoformat()}_{digest[:8]}.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    m = payload["metrics"]
    print(f"wrote {out_path.relative_to(ROOT)}")
    print(
        f"  citation_validity={m['citation_validity_rate']:.2%}  "
        f"answerable={m['answerable_pass_rate']:.2%}  "
        f"action={m['action_correctness_rate']:.2%}  "
        f"abstain_precision={m['abstain_precision']:.2%}  "
        f"escalation={m['escalation_rate']:.2%}  "
        f"failures={len(m['failures'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

