# Decisions log

Append-only. Newest entries at the top. One line per milestone. Follows the rag-data-plane style.

## 2026-12-11: Repo created; judge provider confirmed

Repo created at https://github.com/chetanchandane/serval-agent-eval (the provisional name is
final). Judge provider confirmed: AWS Bedrock, matching rag-data-plane's judge path
(`tests/eval/judge.py`), subject to the $10-per-run ceiling. Model chosen at M5.

## 2026-12-11: M2 client, mock transport, and runner (accepted)

Added `transport.py` (MockTransport is the built path; LiveTransport is written to the documented
shapes but UNTESTED), `mock_agent.py` (a deterministic stand-in that emits documented API shapes),
`mock_transport.py` (routes /v2/tickets, /trigger-agent, /messages, /knowledge-citations,
/workflow-runs/search), and `runner.py` (create ticket, trigger, capture transcript, citations,
workflow runs). `scripts/run_eval.py` writes a run artifact to eval/results/.

Verified: `uv run pytest -m unit` passes (11 tests) and ruff is clean. A full run over 54 requests
produces a stable content hash (0979150b) and a 41 KB artifact. M2 acceptance met.

## 2026-12-11: M3 deterministic scorers (accepted)

Added `scorers/deterministic.py` (citation validity with the rag-data-plane verbatim-quote rule,
resolution, escalation, abstain) and `scorers/metrics.py` (citation validity rate, answerable pass
rate, abstain precision, escalation rate). Two bugs found and fixed while testing: the source
parser kept a trailing period, and the metrics aggregator counted always-true placeholders, which
deflated the rate. Fixed by making `applicable_check` gate which scores count.

`scripts/run_eval.py` now writes a scored artifact with a metrics block.

Verified: `uv run pytest -m unit` passes (16 tests), ruff clean, and a full run reports
citation_validity=100.00%, answerable=100.00%, abstain_precision=100.00%, escalation=100.00%,
0 failures (the mock agent is correct by construction, so the MVP classes clear the bar). M3
acceptance met.

## 2026-12-11: M4 action and should-escalate classes (accepted)

Extended eval/golden/requests.jsonl to 69 requests: 30 answerable, 24 unanswerable, 8 action,
7 should-escalate. Added `expected_workflow` to the fixture schema and a `tool_selection` scorer
(action requests must run the expected workflow). Added `action_correctness_rate` to the metrics.
The should-escalate class already escalates and never runs a workflow, verified by the escalation
scorer.

Verified: `uv run pytest -m unit` passes (21 tests), ruff clean, and a full run reports all four
rates at 100.00% with 0 failures. M4 acceptance met.

Note for M6: the mock agent is correct by construction, so the gate needs a way to inject a
deliberate regression (a "broken" mode) to prove it fails on a real drop. Planned in M6.

## 2026-12-11: M5 judge and M6 gate + CI (accepted)

M5: `scorers/judge.py` grades faithfulness and answer relevance via the Bedrock Converse API, with
a hard `Budget` ceiling (default $10/run, env JUDGE_BUDGET_USD) that raises `BudgetExceeded` before
crossing it. Opt-in; unit tests monkeypatch the client, so CI stays free.

M6: `gate.py` compares a run to `eval/gate.json` (absolute floors plus a 3-point relative drop),
`eval/gate.json` points at the committed clean baseline, and `.github/workflows/eval.yml` runs
units, lint, the eval, the gate, and the regression demo.

Added a `broken` mode to the mock agent that paraphrases cited answers, to simulate a regressed
skill. `serval-eval regression` shows the gate failing on it.

Verified: `uv run pytest -m unit` passes (27 tests), ruff clean. `serval-eval run` reports all
rates at 100%; `serval-eval gate` passes the clean run and `serval-eval regression` fails with
citation_validity 96.67% below the 98% floor. M5 and M6 acceptance met.

Added a `serval-eval` console entry point (run | gate | regression) and a hatchling build backend.

## 2026-12-11: Project approved, scope fixed

Intent: an open, CI-gated evaluation harness for Serval's Help Desk Agent, over its public REST API
and MCP server, as a portfolio artefact for the Software Engineer, Agent Systems role.

Recorded owner answers (BUILD_BRIEF section 10):

1. No Serval instance. Build and demo on the mock transport only; `live` is written to the
   documented shapes but untested.
2. Python 3.12 with uv, reusing rag-data-plane patterns.
3. Showcase: static HTML Scorecard on GitHub Pages, linked from chetanchandane.github.io, plus a
   narrated deck.
4. Paid LLM judge approved, hard ceiling $10 per full run.
5. MVP scope: answerable, unanswerable, action, should-escalate. Adversarial in M7.
6. Timeline: three days build, day four to record.
7. Repo name provisional: serval-agent-eval, public under chetanchandane.

Open: final repo name; judge provider and model at M5.

## 2026-12-11: M0 skeleton (accepted)

Repo, `pyproject.toml`, pytest marker scheme, and stub docs created. Used a `src/` layout, so set
`pythonpath = ["src"]` in pytest config. Verified: `uv sync` installs pytest and ruff,
`uv run pytest -m unit` passes (1 test), `uv run ruff check .` is clean. M0 acceptance met.

## 2026-12-11: M1 fixtures (accepted)

Synthetic corpus written to `eval/golden/`: 10 knowledge docs (IT, HR, security, finance), 30
answerable and 24 unanswerable requests, 10 historical tickets, and 3 personas. Loader is
`src/serval_eval/fixtures.py`. Acceptance tests in `tests/test_fixtures.py` verify the schema, that
every answerable request cites a doc that exists, that unanswerable requests carry no citation, and
that ids and personas are consistent. Verified: `uv run pytest -m unit` passes (7 tests), ruff clean.

Scope note: fixtures drop the temp file == test pattern concern; nothing here needs a network or a
Serval instance. Action and should-escalate classes are added in M4, adversarial in M7.

