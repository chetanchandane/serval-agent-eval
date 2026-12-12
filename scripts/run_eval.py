"""Generate a raw run artifact from the fixture suite (mock transport).

Usage:
    uv run python scripts/run_eval.py            # writes eval/results/<date>_<hash>.json

No network, no credentials. This is the M2/M3 pipeline entry point; scoring is layered on in M3+.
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


def main() -> int:
    fixtures = load_fixtures()
    run = run_suite(MockTransport(fixtures), fixtures, run_id="mock")
    digest = run.content_hash()
    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{date.today().isoformat()}_{digest[:8]}.json"
    payload = run.to_dict()
    payload["content_hash"] = digest
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_path.relative_to(ROOT)}  ({len(run.results)} requests, hash {digest[:8]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

