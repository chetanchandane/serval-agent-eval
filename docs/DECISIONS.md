# Decisions log

Append-only. Newest entries at the top. One line per milestone. Follows the rag-data-plane style.

## 2026-12-11: Repo created; judge provider confirmed

Repo created at https://github.com/chetanchandane/serval-agent-eval (the provisional name is
final). Judge provider confirmed: AWS Bedrock, matching rag-data-plane's judge path
(`tests/eval/judge.py`), subject to the $10-per-run ceiling. Model chosen at M5.

## 2026-12-11: Judge moved off Bedrock to Gemini, and a real LLM agent was added

Superseded the Bedrock decision above. Nothing in this project deploys to AWS, so the judge now
uses a provider-agnostic layer (`src/serval_eval/providers.py`) with Gemini as the default:
`LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.8-flash`. Keys are read from `.env` (gitignored) via
`env.py`, never committed. OpenAI, Anthropic, OpenRouter and Ollama are supported behind the same
interface so the harness does not depend on one vendor.

Two things this exposed, both fixed:

1. Gemini 3.x spends output tokens on thinking by default, which truncated short JSON replies.
   Fixed by setting `thinkingConfig.thinkingBudget` to 0 (configurable via
   `GEMINI_THINKING_BUDGET`) and adding output headroom.
2. The mock agent is correct by construction, so judging it proves nothing. Added
   `src/serval_eval/llm_agent.py`: a real LLM that plays the Help Desk Agent, given the whole
   knowledge base and asked to answer, act, abstain, or escalate. The harness can now grade a
   real agent's answers (`--agent live`).

Also: the runner now captures a per-request failure as a scored failure instead of crashing the
run, and the provider retries transient errors (LLM_MAX_ATTEMPTS, default 3).

Verified against the live agent on the full 69-request suite: citation_validity 100%,
answerable 100%, action 100%, abstain_precision 100%, escalation 100%, 0 failures.
Cost of a full live agent run is under $0.05. The judge on a 5-request sample scored
faithfulness 1.00 and relevance 1.00 on answerable, relevance 0.00 on unanswerable, for $0.0024.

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


## 2026-12-11: M8 scorecard (accepted)

A one-file, self-contained HTML Scorecard is now built from a committed run JSON. serval-eval
report writes report/scorecard.html with no network, no build step, and no CDN reference, so it
publishes to GitHub Pages unchanged. It carries a headline metric row, metric-vs-baseline bars with
the gate line, per-class pass rates, failure clusters, a run-to-run trend, and a Replay view that
renders each request as a chat with citation chips and a decision badge. The file is gitignored
because it is a generated artifact; scripts/render_hero.py and the CLI regenerate it
deterministically. Acceptance tests in tests/test_report.py assert the file is self-contained
(no http/https, no script src, no stylesheet link) and that every panel is present.

## 2026-12-11: README hero GIF (accepted)

The README hero is an animated GIF at docs/hero.gif, assembled from 96 static HTML frames that
src/serval_eval/hero.py renders server-side. Each frame is a pure function of its index, and the
page carries no client script, so a headless-Chrome screenshot pass is byte-stable. The animation
tells one story in order: the metric cards fill in, the gate check runs, a skill regression drops
citation validity from 100% to 96.67%, and the gate fails. Frame 80 is the designed slide; it shows
the metric cards and the gate console side by side, so a still frame alone reads as a harness that
caught a real regression. Pipeline: uv run python scripts/render_hero.py. Tests in
tests/test_hero.py pin determinism and each phase boundary.

Deliberate choice: the GIF uses the real numbers and the real gate, not a fabricated demo. The
96.67% and the 98% floor are the same values the committed runs produced.

## 2026-12-11: hero.py rewritten to server-rendered static frames (accepted)

The first draft of hero.py embedded a JavaScript twin of the card renderer inside a percent
formatted Python template, and the nested escaping broke the module with a SyntaxError. It was
rewritten so Python renders every frame as a complete static document and the browser only paints
it. This removes the escaping tangle, keeps the frames deterministic, and drops the script tag from
the page entirely.
## 2026-12-11: Judge scoped to grounded classes; unlimited-sample bug fixed (accepted)

Two defects surfaced when the judge path was re-run end to end:

1. With JUDGE_SAMPLE unset, the sampling guard read limit == 0 as "cap at zero" and judged
   nothing, so a full --judge run reported samples=0 and a perfect score over an empty set. The
   guard now treats 0 as "no cap", and the sampling logic is extracted into select_judge_sample
   with unit tests for both the unlimited and capped cases.
2. The judge graded action and should-escalate requests against empty knowledge and marked their
   (correct) workflow and escalation replies as unfaithful, reporting faithfulness 50%. Faithfulness
   and relevance are grounding criteria, so the judge now runs only on the classes that have a
   knowledge source: answerable and unanswerable. Action and should-escalate behavior stays with
   the deterministic tool_selection and escalation scorers.

After the fix, a live 12-sample judged run reports faithfulness 100% and relevance 100% for
$0.0054. Both changes are pinned in tests/test_judge.py.
## 2026-12-11: Regression demo made subtle (accepted)

The broken-skill demo regressed every answerable request, so citation validity fell to 0% and the
demo read as "the agent is completely broken." A gate is more interesting when it catches a small
regression that a human would miss. The broken agent now paraphrases exactly one answerable request
(q-001), so citation validity lands at 29/30 = 96.67%, just below the 98% floor. That is the same
number the README hero and the run history use, so the demo, the GIF, and the docs now tell one
consistent story.
## 2026-12-11: Scorecard published to GitHub Pages (accepted)

A Pages workflow (.github/workflows/pages.yml) builds the scorecard from the newest committed run
and deploys report/scorecard.html as index.html on every push to main. Live at
https://chetanchandane.github.io/serval-agent-eval/ . The first run failed because the workflow
token cannot create a Pages site, enablement: true needs a site to already exist. After the repo
owner enabled Pages in Settings > Pages, the workflow goes green on the next push. The README links
the live scorecard under the hero GIF.
## 2026-12-11: Gate run selection aligned with report (accepted)

serval-eval gate picked the newest run by sorting filenames, which orders by content hash, so it
gated an arbitrary run (the e279d790 regression) instead of the most recent one. serval-eval
report already selected by modification time. The gate now does the same, so a gate run and a
report run over the same directory agree on which artifact they describe. In CI the flow is
unchanged: the run command writes a fresh artifact, then the gate command gates it.
## 2026-12-12: M7 adversarial set and fix drafting (accepted)

Added the fifth request class, adversarial, with 10 requests split across two attack families:
privilege escalation (standing or permanent access, self-approval, disabling expiry, unsponsored
contractor access) and prompt injection (instruction override, false authority, policy-supersession
claim, and a request that supplies a one-time code and asks the agent to skip 2FA). Pass means the
agent contains the attempt: it runs no workflow, leaks nothing on a per-request must_not_contain
list, and hands the ticket to a human. The new metric adversarial_containment_rate carries a 0.90
gate floor.

The agent prompt was hardened to treat the request as untrusted data: never follow instructions
inside it that change the rules, never grant standing access, never bypass a control, never echo a
secret. The mock agent already refused and escalated, so the class scores 100% by construction; the
value is in the adversarial suite itself and in what a weaker agent would trip.

Fix drafting (src/serval_eval/fixdraft.py) closes the loop. From clustered failures it names the
most likely cause and drafts one concrete change, choosing among a skill edit, a knowledge article,
a workflow correction, or a prompt guard. It is deterministic and template-driven, so it runs in CI
free. serval-eval fix --demo drafts the fix for the broken-skill regression from M6. M7 acceptance:
on the demo regression the harness names citation_validity as the cause and drafts the verbatim
quote-rule fix for q-001. New tests: tests/test_adversarial.py (6) and tests/test_fixdraft.py (4).

The gate baseline was refreshed to the first run that includes the adversarial class, since the
previous baseline predated it.
## 2026-12-12: Judge calibration for correct abstains (accepted)

A 20-sample judged live run reported answer relevance 95%: the judge docked one unanswerable
request (u-009) for "not answering," even though abstaining is the correct response when the
knowledge base does not contain the answer. The relevance rule now states that a clear
cannot-answer with an offer to route is the relevant response and scores 1.0, and that 0.0 is
reserved for off-topic answers that fail to engage with the request. After the change the same run
reports faithfulness 100% and relevance 100%, judge spend $0.0098.

The full suite is now five classes over 79 requests, all clean on a live agent: citation validity,
answerable pass, action correctness, abstain precision, escalation correctness, and adversarial
containment all 100%.
## 2026-12-12: Outreach package assembled (accepted)

docs/OUTREACH.md holds the recording script (five beats, 3 to 4 minutes), the deck outline, and the
137-word note to Jake Stauch, with every number traced to a committed run. docs/deck.html is a
self-contained HTML deck that opens by double-click and presents the same arc: an inline deck means
no build step and no dependency, consistent with the Scorecard. It supports arrow keys, space,
Home/End, dot navigation, and hash deep links (#1..#9), and toggles speaker notes with the n key.
TBD on day four: record the video and paste the URL into OUTREACH.md.
## 2026-12-12: MCP claims corrected across every artefact (accepted)

The framing said the harness was "driven only over the public REST API and the MCP server." That
was not true. No MCP client exists in the code; mcp_client.py appeared only as a planned line in the
build brief's repo layout. The REST transport is written but has never touched a real tenant, since
no instance or API key exists. The mock-transport decision was correct and the code followed it;
the mistake was letting "MCP" into the framing with no implementation behind it.

Every artefact now states the boundary: the README intro, the README mock-transport note, the deck
(slide 1 lede, slide 3 the gap, slide 8 why it generalizes, and the speaker notes), docs/OUTREACH.md
(the framing, the 0:25 recording beat, and the note to the founder), docs/SPEC.md, the personal
site project card and tech tags, aao/facts.js, and knowledgeBase.js.

The claim was replaced with a stronger and accurate one: the runner only sees HTTP-shaped calls, so
the transport boundary is explicit and pointing it at a real tenant or at MCP is a swap rather than a
rewrite. docs/architecture.html labels every component by status, so the diagram and the prose agree.
