"""Console entry point: `uv run serval-eval <command>`.

Commands:
  run         run the fixture suite and write a scored artifact
              --agent mock|live   mock (default, deterministic) or a real LLM agent
              --judge             also score faithfulness and relevance with the LLM judge
  gate        apply the gate to the newest artifact (or a given path)
  regression  run the broken-skill demo and show the gate failing
  doctor      check provider configuration without running a full suite
  report      build the self-contained HTML Scorecard from the newest run
  deck        build the self-contained outreach deck from the newest run
  fix         draft a proposed fix from the newest run (--demo for the broken-skill demo)
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_fixtures():
    from .env import load_env

    load_env()
    from .fixtures import load_fixtures

    return load_fixtures()


def _build_agent(fixtures, mode: str, broken: bool):
    """mock = the deterministic stand-in; live = a real LLM playing the agent."""
    if mode == "live":
        from .llm_agent import LLMAgent

        return LLMAgent(fixtures=fixtures, broken=broken)
    return None


# The judge grades grounding, so it only runs on the classes that have a knowledge source to
# ground against. Answerable requests carry an expected citation; unanswerable ones have none
# and must abstain. Action and should-escalate behaviour is scored deterministically by
# tool_selection and escalation correctness, not by the judge.
JUDGED_CLASSES = ("answerable", "unanswerable")


def select_judge_sample(results: list, limit: int, classes=JUDGED_CLASSES) -> list:
    """Choose which results to judge.

    Only classes with a defined grounding expectation are eligible. limit == 0 means "no cap,
    judge everything eligible". A truthy limit is spread across eligible classes, because an
    unstratified prefix would only ever grade answerable requests and would hide abstain
    behaviour.
    """
    eligible = [r for r in results if r.cls in classes]
    if not limit or limit >= len(eligible):
        return eligible

    by_class: dict[str, list] = {}
    for result in eligible:
        by_class.setdefault(result.cls, []).append(result)

    ordered = sorted(by_class)
    per_class = max(1, limit // len(ordered))
    selected = []
    for cls in ordered:
        selected.extend(by_class[cls][:per_class])
    i = 0
    while len(selected) < limit and i < len(eligible):
        candidate = eligible[i]
        if candidate not in selected:
            selected.append(candidate)
        i += 1
    return selected[:limit]


def _run_with_judge(run, fixtures, metrics: dict) -> dict:
    """Add judge scores (faithfulness, relevance) to a metrics dict."""
    import os as _os

    from .providers import build_provider
    from .scorers.judge import Budget, judge_answer, knowledge_for

    budget = Budget.from_env()
    provider = build_provider()
    by_id = {r.id: r for r in fixtures.requests}
    judged = []
    limit = int(_os.environ.get("JUDGE_SAMPLE", "0"))
    selected = select_judge_sample(list(run.results), limit)

    for result in selected:
        req = by_id[result.request_id]
        reply = "\n".join(m["body"] for m in result.transcript if m["author"] == "Serval")
        outcome = judge_answer(req, reply, knowledge_for(req, fixtures), budget, provider=provider)
        judged.append(
            {
                "request_id": result.request_id,
                "faithfulness": outcome.faithfulness,
                "answer_relevance": outcome.answer_relevance,
                "reasoning": outcome.reasoning,
            }
        )
    metrics["judge"] = {
        "model": os.environ.get("LLM_JUDGE_MODEL")
        or os.environ.get("LLM_MODEL", "gemini-3.8-flash"),
        "provider": provider.name,
        "samples": len(judged),
        "judge_spend_usd": round(budget.spent_usd, 6),
        "results": judged,
    }
    if judged:
        metrics["faithfulness"] = round(
            sum(j["faithfulness"] for j in judged) / len(judged), 4
        )
        metrics["answer_relevance"] = round(
            sum(j["answer_relevance"] for j in judged) / len(judged), 4
        )
    return metrics


def cmd_run(argv: list[str]) -> int:
    from .mock_transport import MockTransport
    from .runner import run_suite
    from .scorers.metrics import compute_metrics

    agent_mode = "mock"
    use_judge = False
    if "--agent" in argv:
        agent_mode = argv[argv.index("--agent") + 1]
    if "--judge" in argv:
        use_judge = True

    fixtures = _load_fixtures()
    agent = _build_agent(fixtures, agent_mode, broken=False)
    run = run_suite(MockTransport(fixtures, agent=agent), fixtures, run_id=agent_mode)
    digest = run.content_hash()
    payload = run.to_dict()
    payload["content_hash"] = digest
    metrics = compute_metrics(run, fixtures).to_dict()
    if use_judge:
        metrics = _run_with_judge(run, fixtures, metrics)
    payload["metrics"] = metrics

    out = ROOT / "eval" / "results" / f"{date.today().isoformat()}_{digest[:8]}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  (agent={agent_mode})")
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
    print(
        f"broken run citation_validity={metrics['citation_validity_rate']:.2%} "
        f"(baseline {baseline['citation_validity_rate']:.2%})"
    )
    print("GATE PASS" if passed else "GATE FAIL")
    for p in problems:
        print("  -", p)
    return 0


def cmd_gate(argv: list[str]) -> int:
    from .gate import main as gate_main

    return gate_main(["gate", *argv])


def cmd_doctor() -> int:
    from .env import load_env

    load_env()
    from .providers import ProviderError, build_provider, price_per_million

    print(f"LLM_PROVIDER = {os.environ.get('LLM_PROVIDER', '(auto)')}")
    print(f"LLM_MODEL    = {os.environ.get('LLM_MODEL', '(default)')}")
    print(f"JUDGE_BUDGET = ${os.environ.get('JUDGE_BUDGET_USD', '10')}")
    try:
        p = build_provider()
    except ProviderError as exc:
        print(f"provider: NOT CONFIGURED ({exc})")
        return 1
    model = os.environ.get("LLM_MODEL", "gemini-3.8-flash")
    pin, pout = price_per_million(model)
    print(f"provider:    {p.name} (key found)")
    print(f"pricing:     ${pin}/1M in, ${pout}/1M out for {model}")
    return 0


def cmd_report(argv: list[str]) -> int:
    from .report import build_report

    results_dir = ROOT / "eval" / "results"
    runs = [
        p
        for p in sorted(results_dir.glob("*.json"))
        if p.name != "regression_demo.json"
    ]
    if not runs:
        print("no runs found; run `uv run serval-eval run` first", file=sys.stderr)
        return 1
    run_path = Path(argv[0]) if argv else max(runs, key=lambda p: p.stat().st_mtime)
    html = build_report(run_path, ROOT / "eval" / "gate.json", results_dir)
    out = ROOT / "report" / "scorecard.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  ({len(html):,} bytes)")
    print(f"  source run: {run_path.name}")
    return 0


def cmd_deck(argv: list[str]) -> int:
    from .deck import build_deck

    results_dir = ROOT / "eval" / "results"
    runs = [
        p
        for p in sorted(results_dir.glob("*.json"))
        if p.name != "regression_demo.json"
    ]
    if not runs:
        print("no runs found; run `uv run serval-eval run` first", file=sys.stderr)
        return 1
    run_path = Path(argv[0]) if argv else max(runs, key=lambda p: p.stat().st_mtime)
    html = build_deck(run_path, ROOT / "eval" / "golden")
    out = ROOT / "docs" / "deck.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  ({len(html):,} bytes)")
    print(f"  source run: {run_path.name}")
    return 0


def cmd_fix(argv: list[str]) -> int:
    """Draft a proposed fix from the newest run, or from the broken-skill demo with --demo."""
    from .fixdraft import draft_fixes, render_fix_markdown
    from .mock_transport import MockTransport
    from .runner import run_suite

    fixtures = _load_fixtures()
    if "--demo" in argv:
        run = run_suite(MockTransport(fixtures, broken=True), fixtures, run_id="mock-broken")
        headline = (
            "Drafted from the broken-skill demo (M7 acceptance): the harness names the likely "
            "cause of the citation regression and proposes one fix."
        )
    else:
        results_dir = ROOT / "eval" / "results"
        runs = [
            p
            for p in results_dir.glob("*.json")
            if p.name != "regression_demo.json"
        ]
        if not runs:
            print("no runs found; run serval-eval run first", file=sys.stderr)
            return 1
        import json as _json

        newest = max(runs, key=lambda p: p.stat().st_mtime)
        data = _json.loads(newest.read_text(encoding="utf-8"))
        from .runner import RequestResult, RunResult

        run = RunResult(
            run_id=data.get("run_id", "run"),
            transport=data.get("transport", "mock"),
            results=[RequestResult(**r) for r in data["results"]],
        )
        headline = f"Drafted from {newest.name}."

    limit = 1
    if "--all" in argv:
        limit = 99
    fixes = draft_fixes(run, fixtures, limit=limit)
    report = render_fix_markdown(fixes, headline=headline)
    out = ROOT / "report" / "proposed_fix.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"wrote {out.relative_to(ROOT)}")
    return 0


def _print(m: dict) -> None:
    print(
        f"  citation_validity={m['citation_validity_rate']:.2%}  "
        f"answerable={m['answerable_pass_rate']:.2%}  "
        f"action={m['action_correctness_rate']:.2%}  "
        f"abstain_precision={m['abstain_precision']:.2%}  "
        f"escalation={m['escalation_rate']:.2%}  "
        f"adversarial={m.get('adversarial_containment_rate', 0):.2%}  "
        f"failures={len(m['failures'])}"
    )
    if "faithfulness" in m:
        print(
            f"  faithfulness={m['faithfulness']:.2%}  "
            f"answer_relevance={m['answer_relevance']:.2%}  "
            f"judge_spend=${m['judge']['judge_spend_usd']:.4f}"
        )


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "run"
    if cmd == "run":
        return cmd_run(argv[1:])
    if cmd == "gate":
        return cmd_gate(argv[1:])
    if cmd == "regression":
        return cmd_regression()
    if cmd == "doctor":
        return cmd_doctor()
    if cmd == "report":
        return cmd_report(argv[1:])
    if cmd == "deck":
        return cmd_deck(argv[1:])
    if cmd == "fix":
        return cmd_fix(argv[1:])
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2

