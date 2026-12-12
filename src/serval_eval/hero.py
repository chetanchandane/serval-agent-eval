"""Deterministic HTML frames for the README hero GIF.

Each frame is a complete, static HTML document rendered server-side in Python. Nothing in the
page depends on the clock or on client-side scripting, so a plain headless-Chrome screenshot
pass captures an identical frame every time. That keeps the GIF reproducible.

The story, in order:
  1. a run starts and the metric cards fill in
  2. the gate check starts listing its floors
  3. a skill regression lands and citation validity drops below its floor
  4. the gate fails
"""

from __future__ import annotations

from pathlib import Path

TOTAL_FRAMES = 96
FILL_START = 6
FILL_END = 40
GATE_START = 44
REGRESS_START = 52
REGRESS_END = 68

# label, value when the run is green, value after the regression lands, gate floor
METRICS = [
    ("Citation validity", 1.0, 0.9667, 0.98),
    ("Answerable pass rate", 1.0, 1.0, 0.97),
    ("Action correctness", 1.0, 1.0, 0.97),
    ("Abstain precision", 1.0, 1.0, 0.97),
    ("Escalation correctness", 1.0, 1.0, 0.97),
]

# the gate console lists these, in this order
CHECKS = [
    ("citation_validity_rate", 98),
    ("answerable_pass_rate", 97),
    ("action_correctness_rate", 97),
    ("abstain_precision", 97),
    ("escalation_rate", 97),
]

WIDTH = 960
HEIGHT = 500

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 960px; height: 500px; overflow: hidden; }
body {
  background: #0f1216; color: #e8ecf1;
  font: 14px/1.5 -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
  display: flex; flex-direction: column;
}
.head { padding: 24px 34px 0; display: flex; justify-content: space-between;
        align-items: flex-start; }
.title { font-size: 21px; font-weight: 650; letter-spacing: -0.015em; }
.sub { color: #8b96a5; font-size: 12.5px; margin-top: 3px; }
.chip {
  margin-top: 2px; padding: 4px 9px; border-radius: 20px; font-size: 10.5px;
  background: #1e242c; border: 1px solid #2a323c; color: #8b96a5; white-space: nowrap;
}
.cmd {
  display: inline-block; margin-top: 11px; padding: 5px 11px; border-radius: 7px;
  background: #1e242c; border: 1px solid #2a323c; color: #a9b4c2;
  font: 11.5px/1.4 ui-monospace, SFMono-Regular, Menlo, monospace;
}
.cmd b { color: #58a6ff; font-weight: 600; }
.banner {
  margin: 13px 34px 0; padding: 9px 13px; border-radius: 9px; font-size: 12.5px;
  display: flex; align-items: center; gap: 9px; align-self: flex-start;
}
.banner.running { background: #1e242c; border: 1px solid #2a323c; color: #8b96a5; }
.banner.failed {
  background: rgba(248, 81, 73, .13); border: 1px solid rgba(248, 81, 73, .45);
  color: #f85149; font-weight: 600;
}
.dot { width: 7px; height: 7px; border-radius: 50%; background: #58a6ff; flex: none; }
.cross { font-size: 12px; line-height: 1; }
.grid {
  display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px;
  padding: 16px 34px 0; align-items: start;
}
.card {
  background: #171c22; border: 1px solid #2a323c; border-radius: 11px;
  padding: 12px 13px 11px;
}
.card.failing { border-color: rgba(248, 81, 73, .55); background: rgba(248, 81, 73, .06); }
.top { display: flex; justify-content: space-between; align-items: center; gap: 5px; }
.label { font-size: 10.5px; color: #8b96a5; letter-spacing: -0.005em; }
.badge {
  font-size: 8px; font-weight: 700; letter-spacing: .08em; padding: 2px 5px;
  border-radius: 20px; flex: none;
}
.badge.pass { background: rgba(63, 185, 80, .15); color: #3fb950; }
.badge.fail { background: rgba(248, 81, 73, .17); color: #f85149; }
.badge.idle { background: #21272f; color: #6b7686; }
.value {
  font-size: 22px; font-weight: 640; letter-spacing: -.02em; margin: 7px 0 8px;
  font-variant-numeric: tabular-nums;
}
.value.fail { color: #f85149; }
.bar { height: 4px; background: #1e242c; border-radius: 3px; overflow: hidden; }
.bar span { display: block; height: 100%; border-radius: 3px; }
.floor { margin-top: 7px; font-size: 9.5px; color: #6b7686; }
.floor em { font-style: normal; color: #8b96a5; }
.console {
  margin: 14px 34px 0; background: #12161b; border: 1px solid #2a323c; border-radius: 10px;
  padding: 10px 14px 11px;
  font: 11px/1.7 ui-monospace, SFMono-Regular, Menlo, monospace;
  color: #8b96a5;
}
.console .cmdline { color: #6b7686; margin-bottom: 3px; }
.console .cmdline b { color: #58a6ff; font-weight: 600; }
.ok { color: #3fb950; }
.bad { color: #f85149; }
.warn { color: #d29922; }
.muted { color: #6b7686; }
.foot {
  padding: 12px 34px 0; color: #6b7686; font-size: 11px;
  display: flex; justify-content: space-between; gap: 20px;
}
.foot b { color: #8b96a5; font-weight: 600; }
"""


def _ease(t: float) -> float:
    return 1 - (1 - t) ** 3


def _value_at(final: float, regressed: float, frame: int) -> float:
    """The value a metric shows at a given frame."""
    if frame < FILL_START:
        return 0.0
    if frame < FILL_END:
        return final * _ease((frame - FILL_START) / (FILL_END - FILL_START))
    if frame < REGRESS_START:
        return final
    if frame < REGRESS_END:
        t = (frame - REGRESS_START) / (REGRESS_END - REGRESS_START)
        return final + (regressed - final) * _ease(t)
    return regressed


def _card(label, final, regressed, floor, frame: int) -> str:
    value = _value_at(final, regressed, frame)
    started = frame >= FILL_START
    failing = started and value < floor - 0.001 and frame >= REGRESS_START
    if not started:
        badge, badge_cls = "--", "idle"
    elif failing:
        badge, badge_cls = "FAIL", "fail"
    else:
        badge, badge_cls = "PASS", "pass"
    pct = value * 100
    bar_color = "#f85149" if failing else "#3fb950"
    value_cls = "value fail" if failing else "value"
    card_cls = "card failing" if failing else "card"
    return (
        '      <div class="'
        + card_cls
        + '">'
        + '<div class="top"><span class="label">'
        + label
        + '</span><span class="badge '
        + badge_cls
        + '">'
        + badge
        + "</span></div>"
        + '<div class="'
        + value_cls
        + '">'
        + format(pct, ".2f")
        + "%</div>"
        + '<div class="bar"><span style="width:'
        + format(min(pct, 100.0), ".2f")
        + "%;background:"
        + bar_color
        + '"></span></div>'
        + '<div class="floor">floor <em>'
        + format(floor * 100, ".0f")
        + "%</em></div></div>"
    )


def _evaluated(frame: int) -> int:
    """How many of the 69 requests have been scored at a given frame."""
    if frame < FILL_START:
        return 0
    if frame >= GATE_START:
        return 69
    span = GATE_START - FILL_START
    return min(69, int((frame - FILL_START) / span * 69))


def _banner(frame: int) -> str:
    if frame < GATE_START:
        return (
            '<div class="banner running"><span class="dot"></span>'
            + "Running evaluation &mdash; "
            + str(_evaluated(frame))
            + "/69 requests scored</div>"
        )
    if frame < REGRESS_START:
        return (
            '<div class="banner running"><span class="dot"></span>'
            + "Run complete &mdash; 69/69 requests scored, applying gate</div>"
        )
    if frame < REGRESS_END:
        return (
            '<div class="banner running"><span class="dot"></span>'
            + "Re-scoring after agent change &mdash; citation validity dropping</div>"
        )
    return (
        '<div class="banner failed"><span class="cross">&#10007;</span>'
        + "GATE FAILED &mdash; citation_validity 96.67% is below the 98% floor</div>"
    )


def _console(frame: int) -> str:
    """The gate-check console. Lines appear as the gate evaluates each floor."""
    if frame < GATE_START:
        return ""
    rows = []
    rows.append(
        '<div class="cmdline">$ <b>serval-eval</b> gate --config eval/gate.json</div>'
    )
    for key, floor_pct in CHECKS:
        if key == "citation_validity_rate":
            value = _value_at(1.0, 0.9667, frame)
            pct = value * 100
            if frame >= REGRESS_END:
                marker, cls = "&#10007;", "bad"
                value_text = format(pct, ".2f") + "%"
            elif frame >= REGRESS_START:
                marker, cls = "~", "warn"
                value_text = format(pct, ".2f") + "%"
            else:
                marker, cls = "&#10003;", "ok"
                value_text = "100.00%"
            tag = (
                '<span class="bad">  regression</span>'
                if frame >= REGRESS_END
                else ('<span class="warn">  dropping</span>' if frame >= REGRESS_START else "")
            )
        else:
            marker, cls = "&#10003;", "ok"
            value_text = "100.00%"
            tag = ""
        rows.append(
            '<div><span class="'
            + cls
            + '">'
            + marker
            + "</span>  "
            + key.ljust(24)
            + '<span class="'
            + cls
            + '">'
            + value_text.rjust(8)
            + "</span>"
            + '<span class="muted">   floor '
            + str(floor_pct)
            + "%</span>"
            + tag
            + "</div>"
        )
    if frame >= REGRESS_END:
        rows.append(
            '<div class="bad">GATE FAIL &mdash; 1 check below floor, merge blocked</div>'
        )
    return '<div class="console">' + "".join(rows) + "</div>"


def render_frame(frame: int) -> str:
    """Render one frame as a complete static HTML document."""
    cards = "\n".join(_card(*metric, frame) for metric in METRICS)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        "<style>"
        + CSS
        + "</style>\n"
        "</head>\n"
        "<body>\n"
        '<div class="head">\n'
        '  <div>\n'
        '    <div class="title">Serval Agent Eval</div>\n'
        '    <div class="sub">An open, CI-gated evaluation harness for '
        "Serval's Help Desk Agent</div>\n"
        '    <div class="cmd">$ <b>uv run serval-eval</b> run --agent live --judge</div>\n'
        "  </div>\n"
        '  <div class="chip">69 requests &middot; 5 classes</div>\n'
        "</div>\n"
        + _banner(frame)
        + '\n<div class="grid">\n'
        + cards
        + "\n</div>\n"
        + _console(frame)
        + '\n<div class="foot">\n'
        + "  <span>Grounded answers only &mdash; every quoted claim must appear "
        "<b>verbatim</b> in a cited source.</span>\n"
        "  <span><b>CI gate</b> blocks the merge</span>\n"
        "</div>\n"
        "</body>\n"
        "</html>\n"
    )


def write_frames(out_dir: Path, frames: int = TOTAL_FRAMES) -> list[Path]:
    """Write one HTML file per frame and return their paths, in order."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for frame in range(frames):
        path = out_dir / f"frame_{frame:03d}.html"
        path.write_text(render_frame(frame), encoding="utf-8")
        paths.append(path)
    return paths
