# ruff: noqa: E501
"""The HTML shell for the Scorecard.

Kept separate from report.py so the CSS is readable on its own. Everything is inline: the page
opens from the filesystem with no network access.
"""

from __future__ import annotations

from .report import PALETTE

CSS = f"""
:root {{
  --bg: {PALETTE["bg"]};
  --panel: {PALETTE["panel"]};
  --panel-alt: {PALETTE["panel_alt"]};
  --ink: {PALETTE["ink"]};
  --muted: {PALETTE["muted"]};
  --line: {PALETTE["line"]};
  --pass: {PALETTE["pass"]};
  --fail: {PALETTE["fail"]};
  --warn: {PALETTE["warn"]};
  --accent: {PALETTE["accent"]};
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
}}
.wrap {{ max-width: 1180px; margin: 0 auto; padding: 40px 24px 72px; }}
header {{ margin-bottom: 32px; }}
h1 {{ font-size: 26px; font-weight: 650; margin: 0 0 6px; letter-spacing: -0.01em; }}
.sub {{ color: var(--muted); font-size: 14px; }}
.sub code {{
  background: var(--panel-alt); padding: 1px 6px; border-radius: 4px;
  font-size: 12.5px; color: var(--ink);
}}
h2 {{
  font-size: 13px; text-transform: uppercase; letter-spacing: 0.09em;
  color: var(--muted); font-weight: 600; margin: 0 0 14px;
}}
section {{ margin-bottom: 34px; }}
.panel {{
  background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 20px;
}}
.grid {{ display: grid; gap: 14px; }}
.cards {{ grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); }}
.card {{
  background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px;
}}
.card-top {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
.card-label {{ font-size: 12.5px; color: var(--muted); }}
.card-value {{ font-size: 30px; font-weight: 660; letter-spacing: -0.02em; margin: 8px 0 2px;
  font-variant-numeric: tabular-nums; }}
.card-sub {{ font-size: 11.5px; color: var(--muted); min-height: 16px; }}
.bar {{
  height: 4px; background: var(--panel-alt); border-radius: 3px; margin-top: 12px; overflow: hidden;
}}
.bar-fill {{ display: block; height: 100%; border-radius: 3px; }}
.pass {{ color: var(--pass); }}
.fail {{ color: var(--fail); }}
.warn {{ color: var(--warn); }}
.bar-fill.pass {{ background: var(--pass); }}
.bar-fill.fail {{ background: var(--fail); }}
.bar-fill.warn {{ background: var(--warn); }}
.badge {{
  font-size: 10px; font-weight: 700; letter-spacing: 0.07em; padding: 2px 7px; border-radius: 20px;
}}
.badge.pass {{ background: rgba(63,185,80,.14); color: var(--pass); }}
.badge.fail {{ background: rgba(248,81,73,.16); color: var(--fail); }}
.badge.warn {{ background: rgba(210,153,34,.16); color: var(--warn); }}
.pill {{
  display: inline-block; font-size: 12px; font-weight: 650; padding: 1px 8px; border-radius: 20px;
  font-variant-numeric: tabular-nums;
}}
.pill.pass {{ background: rgba(63,185,80,.14); color: var(--pass); }}
.pill.fail {{ background: rgba(248,81,73,.16); color: var(--fail); }}
.pill.warn {{ background: rgba(210,153,34,.16); color: var(--warn); }}
table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
th {{
  text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: 0.07em;
  color: var(--muted); font-weight: 600; padding: 0 10px 9px 0; border-bottom: 1px solid var(--line);
}}
td {{ padding: 9px 10px 9px 0; border-bottom: 1px solid var(--line); }}
tr:last-child td {{ border-bottom: none; }}
.num {{ text-align: right; font-variant-numeric: tabular-nums; padding-right: 16px; }}
.chart {{ width: 100%; height: auto; display: block; }}
.chart-wrap {{ background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
  padding: 18px; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 14px; margin-top: 12px; }}
.legend-item {{ display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--muted); }}
.dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
.cluster {{
  background: var(--panel-alt); border: 1px solid var(--line); border-radius: 10px; padding: 13px 15px;
  margin-bottom: 10px;
}}
.cluster-head {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 9px; }}
.cluster-name {{ font-weight: 600; font-size: 13.5px; }}
.cluster-count {{ color: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.chip {{
  background: var(--bg); border: 1px solid var(--line); border-radius: 6px;
  padding: 2px 8px; font-size: 11.5px; color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}}
.empty {{ color: var(--muted); font-size: 13.5px; margin: 4px 0; }}
.note {{
  font-size: 12.5px; color: var(--muted); border-left: 2px solid var(--line);
  padding-left: 12px; margin-top: 14px;
}}
.tabs {{ display: flex; gap: 6px; margin-bottom: 14px; }}
.tab {{
  font-size: 12.5px; padding: 5px 13px; border-radius: 7px; border: 1px solid var(--line);
  background: var(--panel); color: var(--muted); cursor: pointer; font-family: inherit;
}}
.tab.active {{ background: var(--panel-alt); color: var(--ink); border-color: #3a444f; }}
.panel-view {{ display: none; }}
.panel-view.active {{ display: block; }}
.rq {{ background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px;
  margin-bottom: 12px; }}
.rq-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px;
  margin-bottom: 11px; }}
.rq-id {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--muted); }}
.bubble {{ border-radius: 11px; padding: 11px 14px; margin-bottom: 9px; font-size: 14px; }}
.bubble.user {{ background: var(--panel-alt); border: 1px solid var(--line); }}
.bubble.agent {{ background: rgba(88,166,255,.07); border: 1px solid rgba(88,166,255,.22); }}
.bubble-label {{ font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.07em;
  color: var(--muted); margin-bottom: 5px; }}
.cite {{
  display: inline-block; font-size: 11.5px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  background: rgba(88,166,255,.12); color: var(--accent); border: 1px solid rgba(88,166,255,.25);
  border-radius: 5px; padding: 1px 7px; margin: 4px 5px 0 0;
}}
.meta {{ font-size: 12px; color: var(--muted); margin-top: 9px; }}
.meta b {{ color: var(--ink); font-weight: 600; }}
.verdict {{ margin-top: 11px; padding-top: 11px; border-top: 1px solid var(--line);
  font-size: 12.5px; color: var(--muted); }}
footer {{ color: var(--muted); font-size: 12px; border-top: 1px solid var(--line); padding-top: 18px; }}
"""


def shell(title: str, body: str) -> str:
    """Wrap rendered sections in the page shell."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
{body}
<footer>
  Generated by <code>serval-agent-eval</code>. One self-contained file, no network required.
</footer>
</div>
<script>
document.querySelectorAll('.tab').forEach(function (btn) {{
  btn.addEventListener('click', function () {{
    document.querySelectorAll('.tab').forEach(function (b) {{ b.classList.remove('active'); }});
    document.querySelectorAll('.panel-view').forEach(function (v) {{ v.classList.remove('active'); }});
    btn.classList.add('active');
    document.getElementById(btn.dataset.view).classList.add('active');
  }});
}});
</script>
</body>
</html>
"""

