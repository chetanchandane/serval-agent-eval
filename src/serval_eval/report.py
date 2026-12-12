# ruff: noqa: E501, UP031
"""Render a run artifact into a self-contained HTML Scorecard.

One file, no build step, no server. It opens by double-click and can be published to GitHub
Pages. Charts are drawn with inline SVG and CSS, so there is no CDN dependency and no network
call when someone opens it.

Usage:
    uv run serval-eval report [path/to/run.json]
"""

from __future__ import annotations

import html
import json
from pathlib import Path

# One restrained palette. Colour encodes pass or fail, nothing else.
PALETTE = {
    "bg": "#0f1216",
    "panel": "#171c22",
    "panel_alt": "#1e242c",
    "ink": "#e8ecf1",
    "muted": "#8b96a5",
    "line": "#2a323c",
    "pass": "#3fb950",
    "fail": "#f85149",
    "warn": "#d29922",
    "accent": "#58a6ff",
}

METRIC_LABELS = {
    "citation_validity_rate": "Citation validity",
    "answerable_pass_rate": "Answerable pass rate",
    "action_correctness_rate": "Action correctness",
    "abstain_precision": "Abstain precision",
    "escalation_rate": "Escalation correctness",
    "adversarial_containment_rate": "Adversarial containment",
    "faithfulness": "Faithfulness (judge)",
    "answer_relevance": "Answer relevance (judge)",
}

CLASS_LABELS = {
    "answerable": "Answerable",
    "unanswerable": "Unanswerable",
    "action": "Action",
    "should-escalate": "Should escalate",
    "adversarial": "Adversarial",
}

CHECK_LABELS = {
    "citation_validity": "Citation validity",
    "resolution": "Resolution",
    "escalation": "Escalation",
    "abstain": "Abstain",
    "tool_selection": "Tool selection",
    "adversarial": "Adversarial containment",
}


def _esc(text: object) -> str:
    return html.escape(str(text))


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _gate_thresholds(gate: dict) -> dict:
    return gate.get("thresholds", {})


def _metric_cards(metrics: dict, thresholds: dict, baseline: dict | None) -> str:
    """The headline row: one card per metric, with its baseline and gate floor."""
    cards = []
    for key, label in METRIC_LABELS.items():
        value = metrics.get(key)
        if value is None:
            continue
        floor = thresholds.get(key)
        base = (baseline or {}).get(key)
        if floor is not None and value < floor:
            state, badge = "fail", "FAIL"
        elif base is not None and value < base - thresholds.get("max_relative_drop", 0.03):
            state, badge = "warn", "DROP"
        else:
            state, badge = "pass", "PASS"
        sub = []
        if base is not None:
            sub.append(f"baseline {_pct(base)}")
        if floor is not None:
            sub.append(f"gate ≥ {_pct(floor)}")
        cards.append(
            f"""
        <div class="card">
          <div class="card-top">
            <span class="card-label">{_esc(label)}</span>
            <span class="badge {state}">{badge}</span>
          </div>
          <div class="card-value {state}">{_pct(value)}</div>
          <div class="card-sub">{_esc(" · ".join(sub))}</div>
          <div class="bar"><span class="bar-fill {state}" style="width:{min(value * 100, 100):.2f}%"></span></div>
        </div>"""
        )
    return "".join(cards)


def _class_rows(results: list[dict], metrics: dict) -> str:
    """Per-class pass rates, computed from the failures per request."""
    from collections import defaultdict

    failures_by_request = defaultdict(list)
    for failure in metrics.get("failures", []):
        failures_by_request[failure["request_id"]].append(failure)

    grouped = defaultdict(list)
    for result in results:
        grouped[result["cls"]].append(result)

    rows = []
    for cls in sorted(grouped):
        items = grouped[cls]
        failed = sum(1 for r in items if failures_by_request.get(r["request_id"]))
        rate = 1.0 if not items else (len(items) - failed) / len(items)
        state = "pass" if rate >= 0.999 else ("warn" if rate >= 0.9 else "fail")
        rows.append(
            f"""
        <tr>
          <td>{_esc(CLASS_LABELS.get(cls, cls))}</td>
          <td class="num">{len(items)}</td>
          <td class="num">{len(items) - failed}</td>
          <td class="num">{failed}</td>
          <td class="num"><span class="pill {state}">{_pct(rate)}</span></td>
        </tr>"""
        )
    return "".join(rows)


def _failure_clusters(metrics: dict) -> str:
    """Failures grouped by which check failed, with the offending request ids."""
    from collections import defaultdict

    clusters = defaultdict(list)
    for failure in metrics.get("failures", []):
        clusters[failure["check"]].append(failure["request_id"])

    if not clusters:
        return (
            '<p class="empty">No failures in this run. '
            "Every check passed on every request.</p>"
        )

    blocks = []
    for check, ids in sorted(clusters.items(), key=lambda kv: -len(kv[1])):
        chips = "".join(f'<span class="chip">{_esc(i)}</span>' for i in sorted(set(ids)))
        blocks.append(
            f"""
        <div class="cluster">
          <div class="cluster-head">
            <span class="cluster-name">{_esc(CHECK_LABELS.get(check, check))}</span>
            <span class="cluster-count">{len(set(ids))}</span>
          </div>
          <div class="chips">{chips}</div>
        </div>"""
        )
    return "".join(blocks)


def _trend_chart(history: list[dict]) -> str:
    """Run-to-run trend of the five deterministic rates, as an inline SVG line chart."""
    if len(history) < 2:
        return '<p class="empty">Not enough committed runs to draw a trend yet.</p>'

    width, height = 720, 220
    pad_l, pad_r, pad_t, pad_b = 44, 12, 12, 34
    inner_w = width - pad_l - pad_r
    inner_h = height - pad_t - pad_b

    series = [
        ("citation_validity_rate", PALETTE["accent"]),
        ("answerable_pass_rate", PALETTE["pass"]),
        ("action_correctness_rate", PALETTE["warn"]),
        ("abstain_precision", "#a371f7"),
        ("escalation_rate", "#39c5cf"),
    ]

    n = len(history)
    xs = [pad_l + (i * inner_w / (n - 1) if n > 1 else inner_w / 2) for i in range(n)]

    parts = [
        f'<svg viewBox="0 0 {width} {height}" class="chart" role="img" '
        f'aria-label="Metric trend across runs">'
    ]

    # Gridlines at 0, 25, 50, 75, 100 percent.
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        y = pad_t + inner_h * (1 - frac)
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" '
            f'stroke="{PALETTE["line"]}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" fill="{PALETTE["muted"]}" '
            f'font-size="10" text-anchor="end">{int(frac * 100)}%</text>'
        )

    for key, color in series:
        points = []
        for i, entry in enumerate(history):
            value = entry["metrics"].get(key)
            if value is None:
                continue
            x = xs[i]
            y = pad_t + inner_h * (1 - value)
            points.append(f"{x:.1f},{y:.1f}")
        if len(points) > 1:
            parts.append(
                f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" '
                f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
            )
        for point in points:
            x, y = point.split(",")
            parts.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{color}"/>')

    for i, entry in enumerate(history):
        parts.append(
            f'<text x="{xs[i]:.1f}" y="{height - 10}" fill="{PALETTE["muted"]}" '
            f'font-size="9" text-anchor="middle">{_esc(entry["label"])}</text>'
        )

    parts.append("</svg>")

    legend = "".join(
        f'<span class="legend-item"><span class="dot" style="background:{color}"></span>'
        f"{_esc(METRIC_LABELS.get(key, key))}</span>"
        for key, color in series
    )
    return f'<div class="chart-wrap">{"".join(parts)}<div class="legend">{legend}</div></div>'



def _replay_items(results, metrics):
    """The Replay viewer: each request as a transcript with its verdict."""
    from collections import defaultdict

    failures_by_request = defaultdict(list)
    for failure in metrics.get("failures", []):
        failures_by_request[failure["request_id"]].append(failure)

    items = []
    for result in results:
        reply = next((m["body"] for m in result["transcript"] if m["author"] == "Serval"), "")
        cites = "".join(
            '<span class="cite">%s</span>' % _esc(c["document_id"]) for c in result["citations"]
        )
        workflows = result.get("workflow_runs", [])
        wf_text = ", ".join(w["workflow_name"] for w in workflows)
        problems = failures_by_request.get(result["request_id"], [])
        if problems:
            state, badge = "fail", "FAIL"
        elif result.get("error"):
            state, badge = "fail", "ERROR"
        else:
            state, badge = "pass", "PASS"

        if problems:
            why = " · ".join(
                "%s: %s" % (CHECK_LABELS.get(p["check"], p["check"]), p["reason"])
                for p in problems
            )
        else:
            why = "All checks passed."
        cite_block = "<div style='margin-top:9px'>%s</div>" % cites if cites else ""
        wf_line = " · Workflow <b>%s</b>" % _esc(wf_text) if wf_text else ""
        items.append(
            """
      <div class="rq">
        <div class="rq-head">
          <span class="rq-id">%s</span>
          <span class="pill %s">%s · %s</span>
        </div>
        <div class="bubble user">
          <div class="bubble-label">Employee</div>
          %s
        </div>
        <div class="bubble agent">
          <div class="bubble-label">Agent</div>
          %s
          %s
        </div>
        <div class="meta">
          Status <b>%s</b>%s
        </div>
        <div class="verdict">%s</div>
      </div>"""
            % (
                _esc(result["request_id"]),
                state,
                badge,
                _esc(CLASS_LABELS.get(result["cls"], result["cls"])),
                _esc(result["request"]),
                _esc(reply) if reply else "(no reply)",
                cite_block,
                _esc(result["ticket_status"]),
                wf_line,
                _esc(why),
            )
        )
    return "".join(items)


def render_scorecard(run, gate, history, baseline):
    """Build the full Scorecard HTML."""
    metrics = run.get("metrics", {})
    results = run.get("results", [])
    thresholds = _gate_thresholds(gate)

    judge = metrics.get("judge", {})
    judge_line = ""
    if judge:
        judge_line = " · judged by %s (%s samples, $%.4f)" % (
            judge.get("model"),
            judge.get("samples"),
            judge.get("judge_spend_usd", 0),
        )

    body = """
<header>
  <h1>Serval Agent Eval</h1>
  <div class="sub">
    Run <code>%s</code> ·
    %d requests · agent <code>%s</code> ·
    hash <code>%s</code>%s
  </div>
</header>

<section>
  <h2>Metrics</h2>
  <div class="grid cards">
    %s
  </div>
</section>

<section>
  <div class="tabs">
    <button class="tab active" data-view="view-summary">Summary</button>
    <button class="tab" data-view="view-replay">Replay</button>
  </div>

  <div class="panel-view active" id="view-summary">
    <section>
      <h2>Per-class pass rates</h2>
      <div class="panel">
        <table>
          <thead><tr><th>Request class</th><th class="num">Requests</th><th class="num">Passed</th>
          <th class="num">Failed</th><th class="num">Pass rate</th></tr></thead>
          <tbody>%s</tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>Metric trend across committed runs</h2>
      %s
    </section>

    <section>
      <h2>Failure clusters</h2>
      <div class="panel">
        %s
        <div class="note">
          Failures are grouped by the check that caught them. Every fix in this project's history
          went into the agent prompt, the fixture wording, or the knowledge base, never into a
          scorer's threshold.
        </div>
      </div>
    </section>
  </div>

  <div class="panel-view replay" id="view-replay">
    %s
  </div>
</section>
""" % (
        _esc(run.get("run_id", "run")),
        len(results),
        _esc(run.get("transport", "mock")),
        _esc(run.get("content_hash", "")[:12]),
        _esc(judge_line),
        _metric_cards(metrics, thresholds, baseline),
        _class_rows(results, metrics),
        _trend_chart(history),
        _failure_clusters(metrics),
        _replay_items(results, metrics),
    )

    from .report_html import shell

    return shell("Serval Agent Eval Scorecard", body)


def load_history(results_dir):
    """Load every committed run for the trend chart, oldest first."""
    import json
    from pathlib import Path

    entries = []
    for path in sorted(Path(results_dir).glob("*.json")):
        if path.name == "regression_demo.json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if "metrics" not in data:
            continue
        entries.append({"label": path.stem.split("_")[-1][:6], "metrics": data["metrics"]})
    return entries


def build_report(run_path, gate_path, results_dir):
    """Render the Scorecard for one run and return the HTML string."""
    import json
    from pathlib import Path

    run = json.loads(Path(run_path).read_text(encoding="utf-8"))
    gate = json.loads(Path(gate_path).read_text(encoding="utf-8"))

    baseline = None
    baseline_name = gate.get("baseline")
    if baseline_name:
        baseline_path = Path(results_dir) / baseline_name
        if baseline_path.exists():
            baseline = json.loads(baseline_path.read_text(encoding="utf-8")).get("metrics")

    history = load_history(results_dir)
    return render_scorecard(run, gate, history, baseline)
