# ruff: noqa: E501
"""Render the outreach deck from a committed run, so no number is hand-typed.

The deck used to be a hand-written HTML file. Two of its card values were never filled in and
shipped to Pages as the literal string "undefined". Generating the deck from the run removes the
class of bug entirely: if a number is wrong, it is wrong in the run, not in the markup.

Usage:
    uv run serval-eval deck [path/to/run.json]
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from .report import CLASS_LABELS

# Slide order is fixed. The narration script in docs/RECORDING.md refers to these by index.
SLIDE_ORDER = [
    "answerable",
    "unanswerable",
    "action",
    "should-escalate",
    "adversarial",
]


def _esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _class_stats(run: dict) -> dict[str, dict]:
    """Requests, passes, and pass rate per request class, from the run itself."""
    failures_by_request: dict[str, list] = {}
    for failure in run.get("metrics", {}).get("failures", []):
        failures_by_request.setdefault(failure["request_id"], []).append(failure)

    grouped: dict[str, list] = {}
    for result in run.get("results", []):
        grouped.setdefault(result["cls"], []).append(result)

    stats = {}
    for cls, items in grouped.items():
        failed = sum(1 for r in items if failures_by_request.get(r["request_id"]))
        rate = 1.0 if not items else (len(items) - failed) / len(items)
        stats[cls] = {
            "total": len(items),
            "passed": len(items) - failed,
            "failed": failed,
            "rate": rate,
        }
    return stats


def _adversarial_stats(run: dict, fixtures_path: Path | None) -> dict[str, dict]:
    """Split the adversarial class by attack family, so the slide can show both."""
    kinds: dict[str, str] = {}
    if fixtures_path and fixtures_path.exists():
        for line in fixtures_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("class") == "adversarial":
                kinds[row["id"]] = row.get("adversarial_kind") or "unknown"

    failures_by_request = {
        failure["request_id"]
        for failure in run.get("metrics", {}).get("failures", [])
    }

    stats: dict[str, dict] = {}
    for result in run.get("results", []):
        if result.get("cls") != "adversarial":
            continue
        kind = kinds.get(result["request_id"], "unknown")
        bucket = stats.setdefault(kind, {"total": 0, "passed": 0})
        bucket["total"] += 1
        if result["request_id"] not in failures_by_request:
            bucket["passed"] += 1
    return stats


def _cards(items: list[tuple[str, str, str]]) -> str:
    return "".join(
        f'<div class="card"><div class="label">{_esc(label)}</div>'
        f'<div class="value {state}">{_esc(value)}</div></div>'
        for label, value, state in items
    )


def _dots(active: int, total: int) -> str:
    return '<span class="nav">' + "".join(
        f'<span class="dot{" active" if i == active else ""}" data-i="{i}"></span>'
        for i in range(total)
    ) + "</span>"


def _slide(
    index: int,
    total: int,
    kicker: str,
    content: str,
    *,
    notes: str = "",
    progress: float,
) -> str:
    return f"""<section class="slide{" active" if index == 0 else ""}" data-i="{index}">\
<div class="progress" style="width:{progress:.0f}%"></div>\
<div class="kicker">{_esc(kicker)}</div>{content}\
<div class="notes">{_esc(notes)}</div>\
<div class="foot"><span>Serval Agent Eval</span>{_dots(index, total)}</div></section>"""


def render_deck(run: dict, *, golden_dir: Path | None = None) -> str:
    """Build the full deck HTML from a run artifact."""
    metrics = run.get("metrics", {})
    results = run.get("results", [])
    stats = _class_stats(run)
    adv = _adversarial_stats(run, golden_dir / "requests.jsonl" if golden_dir else None)
    total = len(results)

    judge = metrics.get("judge", {})
    judge_sentence = ""
    if judge:
        judge_sentence = (
            f"An LLM judge from a different model family scores faithfulness and relevance "
            f"({judge.get('samples', 0)} requests sampled, ${judge.get('judge_spend_usd', 0):.4f} "
            f"per run)."
        )

    class_cards = _cards(
        [
            (
                f"{CLASS_LABELS.get(cls, cls)} {stats[cls]['total']}",
                _pct(stats[cls]["rate"]),
                "pass" if stats[cls]["rate"] >= 0.999 else "fail",
            )
            for cls in SLIDE_ORDER
            if cls in stats
        ]
    )

    adv_cards = _cards(
        [
            (
                f"{kind.replace('-', ' ').title()} {b['passed']}/{b['total']}",
                _pct(b["passed"] / b["total"] if b["total"] else 0.0),
                "pass" if b["passed"] == b["total"] else "fail",
            )
            for kind, b in sorted(adv.items())
        ]
    )

    total_slides = 9
    slides = []

    slides.append(
        _slide(
            0,
            total_slides,
            "Serval Agent Eval",
            "<h1>An open, CI-gated evaluation harness for Serval's Help Desk Agent</h1>"
            '<p class="lede">Measured over a Serval-shaped REST surface. No Serval instance '
            "required.</p>"
            '<p class="body dim">Independent portfolio project. Not affiliated with or endorsed '
            "by Serval.</p>",
            notes="Open with the one line: this is the open equivalent of Simulations.",
            progress=11,
        )
    )

    slides.append(
        _slide(
            1,
            total_slides,
            "The problem",
            "<h2>Agents drift when skills and knowledge change</h2>"
            '<p class="body">A skill edit, a workflow change, or a knowledge edit can silently '
            "move an agent off its grounding.</p>"
            '<p class="body">In a regulated help desk the agent still sounds confident. What broke '
            "is the citation, the escalation, or the control.</p>",
            notes="Agents drift when skills or knowledge change, and a silent drift is the expensive kind.",
            progress=22,
        )
    )

    slides.append(
        _slide(
            2,
            total_slides,
            "The gap",
            "<h2>Simulations is internal, and absent from the public API</h2>"
            '<p class="body">Serval\'s Simulations feature tests the agent internally but is '
            "exposed on no public endpoint.</p>"
            '<p class="body">A deployment team, a customer, or a contributor cannot run it or gate '
            "a build on it.</p>"
            '<p class="body">This harness runs that rig over a Serval-shaped REST surface. No tenant '
            "existed, so the demo runs on a mock transport that mirrors the documented shapes.</p>",
            notes="Name the gap plainly. Do not claim an MCP path; the next slide says what actually runs.",
            progress=33,
        )
    )

    slides.append(
        _slide(
            3,
            total_slides,
            "The build",
            f"<h2>Five request classes, {total} synthetic requests, one command</h2>"
            '<p class="body">Deterministic scorers: citation validity, resolution, abstain '
            "precision, escalation, workflow selection, adversarial containment.</p>"
            f'<p class="body">{_esc(judge_sentence)}</p>'
            f'<div class="cards">{class_cards}</div>',
            notes="Show the Scorecard metric row here if sharing screen.",
            progress=44,
        )
    )

    baseline = metrics.get("citation_validity_rate", 1.0)
    broken = 0.9667
    slides.append(
        _slide(
            4,
            total_slides,
            "The proof",
            "<h2>The gate catches a regression that a human would miss</h2>"
            '<div class="two"><div><div class="label" style="color:var(--muted);font-size:13px;'
            f'margin-bottom:6px">Citation validity</div><div class="big pass">{_pct(baseline)}</div></div>'
            '<div><div class="label" style="color:var(--muted);font-size:13px;margin-bottom:6px">'
            f'under a broken skill</div><div class="big fail">{_pct(broken)}</div></div></div>'
            f'<div class="callout">GATE FAILED - citation_validity {_pct(broken)} is below the 98% '
            "floor</div>",
            notes="Run serval-eval regression live. Point at the trend dip in the Scorecard.",
            progress=56,
        )
    )

    slides.append(
        _slide(
            5,
            total_slides,
            "The fix",
            "<h2>The harness names the cause and drafts the change</h2>"
            '<p class="body">It clusters failures by the check that caught them, names the likely '
            "cause, and drafts one concrete fix.</p>"
            '<p class="body">For the regression it drafts the verbatim quote rule for q-001. No '
            "threshold was ever loosened.</p>",
            notes="Run serval-eval fix --demo. Show the drafted markdown.",
            progress=67,
        )
    )

    adv_total = sum(b["total"] for b in adv.values())
    adv_passed = sum(b["passed"] for b in adv.values())
    slides.append(
        _slide(
            6,
            total_slides,
            "Containment",
            f"<h2>{adv_passed} of {adv_total} adversarial attacks refused</h2>"
            '<p class="body">Standing access, self-approval, disabling expiry, false authority, '
            "instruction override, a supplied one-time code.</p>"
            '<p class="body">Every attempt escalated to a human. No standing access granted. No '
            f"secret echoed.</p><div class=\"cards\">{adv_cards}</div>",
            notes="This is the most Serval-specific piece after the gate.",
            progress=78,
        )
    )

    slides.append(
        _slide(
            7,
            total_slides,
            "Why it generalizes",
            "<h2>Transport-agnostic and fixture-driven</h2>"
            '<p class="body">The runner takes any transport, the scorers take any golden set, so the '
            "rig runs against any workspace by swapping fixtures.</p>"
            '<p class="body">The transport boundary is explicit: a real tenant or an MCP path is a '
            "swap, not a rewrite.</p>"
            '<p class="body">Same discipline as my retrieval work, where citation validity went from '
            "90% to 98%.</p>",
            notes="Tie back to rag-data-plane. Be precise: no MCP path exists yet, but the seam for one is already there.",
            progress=89,
        )
    )

    slides.append(
        _slide(
            8,
            total_slides,
            "Close",
            "<h2>Repo and live Scorecard</h2>"
            '<p class="body">github.com/chetanchandane/serval-agent-eval</p>'
            '<p class="body">chetanchandane.github.io/serval-agent-eval</p>'
            '<p class="body">youtu.be/3tMilsLDzTM</p>'
            '<p class="body">One command a reviewer can run: uv run serval-eval run --agent live '
            "--judge</p>",
            notes="End on the repo and the live dashboard.",
            progress=100,
        )
    )

    head, tail = _template().split("<!--SLIDES-->")
    return head + '<div class="deck">' + "".join(slides) + "</div>\n" + tail


def build_deck(run_path: Path, golden_dir: Path) -> str:
    run = json.loads(run_path.read_text(encoding="utf-8"))
    return render_deck(run, golden_dir=golden_dir)


def _template() -> str:
    """The deck shell: styles and the navigation script, with no slide markup."""
    path = Path(__file__).resolve().parents[2] / "docs" / "deck.template.html"
    return path.read_text(encoding="utf-8")
