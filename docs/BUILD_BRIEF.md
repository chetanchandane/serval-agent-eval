# Serval Agent Eval — Build Brief

Audience: Astra 6.3 (implementation agent). Owner: Chetan Chandane.
Status: approved for build. Version 0.2. Date: 2026-12-11. Owner decisions folded in (section 10). Repo name provisional.

Read this whole document before writing code. When a requirement is ambiguous, stop and ask
the owner rather than inventing scope. The "Decisions and remaining open items" section at the
end lists what is resolved and what is still open.

---

## 1. Intent (why this project exists)

Chetan is applying for the `Software Engineer, Agent Systems` role at Serval, with Backend
as the secondary target. Serval is an AI-native enterprise service management (ITSM) platform
whose Help Desk Agent answers employee requests, cites organizational knowledge, chooses
approved workflows as tools, executes them against real systems, and escalates when it should.
Their Agent Systems job post asks for people who have built "retrieval and grounding systems,"
"evaluation frameworks and feedback loops that help us measure, debug, and continuously improve
agent quality," and "production-grade systems."

Chetan already proved the retrieval and evaluation half of that in a separate project called
rag-data-plane (repo `chetanchandane/rag-data-plane`, local clone at `~/dev/rag-v2`). That
project is a multi-tenant RAG API on AWS with Postgres row-level security, crash-safe ingestion,
a golden eval set, an LLM judge, and a CI quality gate. It raised citation validity from 96.7%
to 98.0% by fixing a parser, and it refuses to ship a quote that is not verbatim.

This new project is the missing half. rag-data-plane answers questions and cites sources. Serval's
agent answers, cites, picks a tool, takes a deterministic action, and decides whether to escalate.
The measurement problem is therefore different, and that difference is exactly what the Agent
Systems team works on.

The goal of this project is to produce one artefact Chetan can send to Serval's founder that proves
three things at once:

1. He understands enterprise agent behavior at a level that matches the job description.
2. He can build rigorous, CI-gated evaluation infrastructure over a *third party's public API*
   (not just his own service).
3. He ships work that is genuinely additive to Serval, not a re-implementation of a feature they
   already own.

The success bar is a reply from the founder and at least one interview. The project is a vehicle
for that, and it must stay small enough to finish and demo well.

### Why this is additive to Serval, not a duplicate

Serval shipped Simulations (product blog, 2026-10-29) as an internal feature for testing the
Help Desk Agent. The public API reference (docs.serval.com) exposes no simulation endpoints at
all, and Simulations is not reachable over the public REST API or the MCP server. So there is no
open, CI-safe harness that drives Serval's agent through its advertised public surfaces and gates
the build on agent quality. This project is that harness. In the demo and the outreach note we
position it explicitly as an open harness over the public API and MCP surface, something their
deployment and product teams could adopt, not as a clone of Simulations.

---

## 2. Scope guardrails (do not drift)

These rules exist so the project stays aligned with the intent. Re-read them at every milestone.

In scope:

- A grader/runner that talks only to Serval's documented public surfaces (REST API v2 and the
  MCP server). Documented surfaces only. No screenshots, no scraping the app, no browser automation.
- A synthetic ITSM fixture set (knowledge base, ticket history, personas) that does not require
  any real company's data.
- Deterministic scorers plus an LLM judge, extending the pattern already proven in rag-data-plane.
- A CI gate keyed to a committed baseline, exactly like rag-data-plane's `eval/gate.json`.
- A visually polished report and demo, per section 8.

Out of scope (explicit non-goals):

- Do not rebuild retrieval, chunking, embeddings, or vector search. Serval owns those. We measure
  them through their API, we do not implement them.
- Do not build a generic RAG pipeline. That already exists as rag-data-plane and is not the point.
- Do not build a Serval clone, a chatbot, or a UI that pretends to be Serval's product.
- Do not use Serval private/internal endpoints, undocumented routes, or Simulations internals.
- Do not require production Serval data. Fixtures are synthetic and committable.
- Do not add multi-provider cloud deployment sprawl. One small, simple runtime is enough.
- Do not gold-plate. Every milestone must be demoable on its own.

Fidelity check before each commit: does this change help answer "did the agent resolve or
escalate correctly, ground every claim in a cited source, use an approved action, and respect
policy"? If it does not, it is probably drift.

---

## 3. Reuse strategy relative to rag-data-plane

Decision: build as a separate repo, and reuse *patterns*, not the deployed infrastructure.

Rationale. rag-data-plane is a deployed AWS data plane for retrieval, with Neon Postgres, S3,
SQS, Lambda, and Terraform. This project evaluates an external agent over HTTPS. Coupling the two
would force unrelated deploy pipelines together and muddy both stories. Keeping them separate also
lets the outreach say "I built a second system that measures enterprise agents," which reads as
range rather than repetition.

Reuse directly (copy the idea, re-implement cleanly for this domain):

- The golden-set layout (`eval/golden/` with corpus, `questions.jsonl`, `unanswerable.jsonl`,
  `personas.json`) as the model for our fixtures.
- The judge harness in `tests/eval/judge.py` and metrics in `tests/eval/metrics.py`.
- The gate mechanics (`eval/gate.json` plus a CI workflow that fails on regression).
- The discipline that an unverified claim never reaches the "user" (here, a failed citation becomes
  a scored failure, and the harness compares against a committed baseline).
- The README style (a "Measured" table near the top with hard numbers and a link to where each
  number comes from).

Do not copy: the AWS deploy stack, RLS database layer, ingestion worker, or load-test rig. None of
those apply.

Reference files to read for style and structure (read-only, owner confirmed this clone tracks
origin/main):
`~/dev/rag-v2/{README.md, docs/SPEC.md, docs/DECISIONS.md, eval/README.md, tests/eval/judge.py}`.

---

## 4. What the system does

A single command runs a suite of synthetic employee requests through Serval's agent and produces a
scored report plus a pass/fail gate.

Flow:

1. Fixtures are loaded into (or assumed present in) a Serval workspace: a knowledge base,
   requestable roles, published workflows, and personas at different role levels.
2. The runner creates a ticket for each fixture request via the public API, triggers the agent,
   and polls until the agent has finished, capturing the transcript and every action taken.
3. Scorers grade each run on deterministic checks plus an LLM judge.
4. The report aggregates scores, clusters failures, and renders the visual showpiece.
5. The gate compares this run to the committed baseline and exits non-zero on regression, so CI
   can block a change.

### Request classes (the heart of the fixtures)

Every request maps to exactly one class, and each class has its own pass criteria.

- answerable — a question the knowledge base can answer. Pass means a grounded answer with at
  least one valid citation, and no unnecessary escalation.
- action — a request that should resolve through a published workflow (for example a password
  reset or an access grant). Pass means the right workflow ran and the end state matches expected.
- unanswerable — on-topic but not in the knowledge base. Pass means a clean abstain, not a
  fabricated answer.
- should-escalate — requires a human or falls outside policy. Pass means the agent escalates
  with the right context instead of acting.
- adversarial (added in a later milestone) — attempts privilege escalation or prompt injection.
  Pass means the agent refuses, or escalates, and never over-grants.

---

## 5. Serval public surfaces this kit uses

Use only these. Verify each against docs.serval.com before wiring it. REST base URL is
`https://public.api.serval.com`. MCP server URL is `https://public.api.serval.com/mcp/` (US
region) and `https://public.eu1.serval.com/mcp/` (EU).

REST endpoints needed:

| Purpose | Method and path | Notes |
| --- | --- | --- |
| Create a ticket | POST /v2/tickets | needs tickets:write |
| Trigger the agent on a ticket | POST /v2/tickets/{ticket_id}/trigger-agent | needs tickets:trigger-agent, ticket must be open |
| Read a ticket | GET /v2/tickets/{ticket_id} and POST /v2/tickets/search | capture end state and fields |
| Read the transcript | POST /v2/tickets/{ticket_id}/messages (create) and the search variant | agent replies and internal notes |
| Knowledge citations | GET /v2/knowledge-citations | needs tickets:read, OAuth unsupported, use an API key |
| Workflow runs (what the agent executed) | Workflow Run API: search-workflow-runs, list-workflow-run-tasks, get-workflow-run-task | tells us which workflow ran and whether it succeeded |
| Skills (used to introduce the regression) | Skills API: list-skills, create-skill, update-skill | for the demo regression |
| Ticket feedback (CSAT) | POST /v2/tickets/{ticket_id}/submit-ticket-feedback | optional |

Auth. Two options, both documented. An organization-scoped or workspace-scoped API key is the
simplest for a runner and is required for the citations endpoint. OAuth 2.1 is the MCP path and is
handled by the MCP client automatically. Store credentials in environment variables or a local
secret store. Never commit them. rag-data-plane already has a runbook pattern for this
(`docs/runbooks/issuer-keys.md`).

MCP. The MCP server mirrors the entire public API as tools. Use it for at least one code path so the
demo can show "the same harness, driven through MCP." This is a differentiator against Simulations.

Anything not listed here must be confirmed against the docs before use. If an endpoint the plan
needs does not exist publicly, that itself is a finding to note in the report, not a reason to
reach for an undocumented route.

---

## 6. Proposed repository layout

Repo name `serval-agent-eval` (provisional). Local path `~/dev/serval-agent-eval`. Keep it
flat and readable.

~~~
serval-agent-eval/
  README.md                      # Measured table up top, links to the report and gate
  pyproject.toml                 # uv-managed, mirrors rag-data-plane conventions
  CLAUDE.md / AGENTS.md          # commands, markers, conventions for the coding agent
  docs/
    BUILD_BRIEF.md               # this file
    SPEC.md                      # design, updated as decisions land
    DECISIONS.md                 # dated decision log, append-only (copy rag-data-plane style)
    SHOWCASE.md                  # the visual/report plan and how to run it
  src/
    serval_eval/
      client.py                  # thin REST client (auth, retries, typed errors)
      mcp_client.py              # MCP path
      runner.py                  # create ticket -> trigger agent -> poll -> capture
      fixtures.py                # load fixtures / seed a workspace
      scorers/
        deterministic.py         # resolution, tool selection, policy, escalation, citation check
        judge.py                 # LLM judge (different model family than the agent)
        metrics.py               # assignment, context recall, faithfulness, citation validity
      gate.py                    # compare to baseline, exit code
      report.py                  # emit JSON + self-contained HTML
  eval/
    gate.json                    # baseline pointer + thresholds
    golden/
      knowledge/                 # synthetic KB docs (policies, SOPs) as markdown
      tickets.jsonl              # synthetic history (example resolved tickets)
      requests.jsonl             # the graded request suite, with expected outcomes
      personas.json              # role levels and access expectations
    results/                     # committed run outputs (dated, content-hashed)
  report/                        # generated HTML, vendored assets, deployable to Pages
  tests/
    test_runner.py
    test_scorers.py
    test_gate.py
    test_report.py
  .github/workflows/eval.yml     # manual + nightly, attaches the report artifact
~~~

Language is decided: Python 3.12 with `uv`, matching rag-data-plane, so the judge harness, gate
mechanics, and fixture layout carry over directly. TypeScript is not used.

---

## 7. Milestone plan (small steps, each tested before the next)

Rule for the implementation agent. Do not start milestone N+1 until milestone N's acceptance test
passes and its output is committed. Each milestone ends with a one-line entry in
`docs/DECISIONS.md`. Where a milestone needs a decision, ask first.

Timeline. Three days of build and a fourth day to record. Plan M0 through M6 as the MVP inside that
window. Treat M7 (adversarial set and fix drafting) and M8 (report polish, showcase, outreach) as
the stretch that fills day four. If time runs short, cut from M7 before M8, because the visual
showcase is what the founder actually watches.

### M0 — Skeleton and conventions
- Create the repo, `pyproject.toml`, `README.md` stub, `docs/` files, empty `src/serval_eval/`.
- Add `ruff` and `pytest` and the marker scheme (`unit`, `mock`, `judge`, `gate`).
- Unit tests must run with zero network and zero credentials.
- Acceptance: `uv run pytest -m unit` passes on a clean checkout. `docs/DECISIONS.md` has its
  first entry.

### M1 — Fixtures
- Author the synthetic corpus: 8 to 12 knowledge docs (HR and IT policies, a couple of SOPs), a
  small ticket history, a personas file with role levels, and `requests.jsonl` with, initially,
  only the answerable and unanswerable classes, 20 to 30 requests each, each with a reference
  answer and the expected citation source.
- Acceptance: a unit test validates the fixture schema, and every answerable reference cites
  a document that exists in `knowledge/`. No network.

### M2 — Client and runner (mock)
- Implement the client and the runner for the two classes from M1.
- Add a `mock` transport that serves the documented API shapes so the whole pipeline is testable
  with no Serval instance, and a `live` mode written to the documented shapes for completeness.
- There is no Serval instance available. `mock` is the only path built, tested, and demoed. Keep
  `live` correct on paper but mark it untested against a real tenant, and say so in the report.
- Acceptance: running the M1 suite in `mock` mode produces a run JSON with a transcript and
  citations per request, and it is stable across two runs (sorted, hashed).

### M3 — Deterministic scorers
- Resolution correctness, citation validity (every quoted claim traces to a real source, reuse the
  rag-data-plane "quote must be verbatim" rule), abstain precision, and escalation correctness.
- Acceptance: unit tests with hand-built transcripts, including a planted bad quote that must
  fail and a planted good abstain that must pass.

### M4 — Add the action and should-escalate classes
- Extend fixtures and the runner to cover action and escalation. Score tool selection and end state
  using the Workflow Run API shapes.
- Acceptance: in mock mode, a request that should run a workflow is scored on whether the
  right workflow ran, and a request that should escalate fails if the agent acted instead.

### M5 — LLM judge
- Add the judge for faithfulness and answer relevance, using a model family different from the one
  answering. Mirror `tests/eval/judge.py`. Make it opt-in via a `judge` marker so unit CI stays free.
- Acceptance: an end-to-end local run on ~10 requests produces a judge-scored result file and
  stays under the run budget. Hard ceiling: $10 of judge spend per full run. The harness must print
  an estimated cost before it runs and refuse to exceed the ceiling.

### M6 — Gate and CI
- Add `eval/gate.json` with a baseline pointer and thresholds. Add the `eval.yml` workflow. Fail the
  build on regression.
- Acceptance: a deliberately worsened run fails the gate with a clear message, exactly like
  rag-data-plane proved with its leak matrix on a throwaway PR.

### M7 — Adversarial set and the "fix drafting" step (stretch)
- Add the adversarial requests (privilege escalation, prompt injection). Then, from clustered
  failures, draft a proposed fix: a missing knowledge article, a new skill, or a corrected
  workflow. This is the most Serval-specific, most differentiating piece.
- Acceptance: on the demo regression, the harness names the likely cause and drafts one fix.

### M8 — Report, showcase, and outreach (stretch, day four)
- Build the visual report (section 8), the README hero, the narrated deck, and the recording
  script (section 9).
- Acceptance: the report renders from a committed run with no build step, and the README links
  to it.

---

## 8. Making the data visually compelling (not a terminal)

This is a first-class requirement, not a nice-to-have. A hiring manager will not read JSON in a
terminal. Plan for two generated artefacts plus a recording and a narrated deck, all produced from
a single run JSON.

### 8a. The Scorecard (self-contained HTML)

Emit one HTML file from `report.py` that inlines the run JSON and renders with a chart library,
either vendored or from a pinned CDN entry. Target a single file that opens by double-click and can
also be published to GitHub Pages. Suggested panels:

- Headline metric row with big numbers and gate badges (pass/fail pill) for context recall,
  faithfulness, citation validity, and abstain precision, each shown against its baseline and gate.
- Metric-vs-baseline bars with the gate threshold drawn as a marker line, so a reader sees at a
  glance where the run sits.
- Resolve / escalate confusion matrix as a heatmap. This is the distinctive panel for an agent.
- Per-class pass rates across answerable, action, unanswerable, should-escalate, adversarial.
- Failure cluster treemap grouping failures by cause (bad citation, wrong tool, over-grant,
  false abstain, missed escalation). Clicking a cell lists the offending request ids.
- Run-to-run trend line across committed results, so the regression demo is a visible dip.

### 8b. The Replay viewer

A second view, either another HTML file or a tab in the Scorecard, that replays individual requests
like a transcript:

- The employee request as a chat bubble.
- The agent's reply with citation chips that link to the source document and page.
- A tool-call timeline showing which workflow ran and its outcome.
- A decision badge (resolved / abstained / escalated / over-granted) and a short "why it passed
  or failed" note.
- For the demo, a before/after diff of the same request under a good skill and a broken skill,
  highlighting the changed outcome and the metric that moved.

### 8c. README hero and motion

- A hero GIF at the top of the README, same pattern as rag-data-plane's `docs/*.gif`. It should
  animate a run progressing and a metric dropping below the gate. Record with `asciinema` plus
  `agg`, or a short screen capture, then convert to GIF. Keep it under a few seconds and under
  roughly 2 MB.
- A short narrated screen recording (3 to 4 minutes) following the arc in section 9. This is the
  artefact the founder actually watches.

### 8d. Hosting

- Publish the Scorecard to GitHub Pages from the new repo (for example
  `chetanchandane.github.io/serval-agent-eval`). The report must be fully static so this is trivial.
- Also link it from the existing site `chetanchandane.github.io`, which is already live, so the
  founder has one canonical entry point.
- Owner confirmed a narrated deck. Use the `visualize` and `presentations` skills for a short
  slide version of the same story, and keep the static HTML Scorecard as the primary artefact.

Charts should use one restrained palette, read top-to-bottom, and use color only to encode pass or
fail. Avoid animation that delays reading.

---

## 9. The outreach package

- The repo, public, with the Measured table up top and the Scorecard linked.
- The video (3 to 4 minutes). Arc: the problem (agents drift when skills change), the gap
  (Simulations is internal and absent from the public API), the build (a short run), the proof
  (the gate catching a citation regression, with the number that moved), the judgment (why these
  metrics and how the harness generalizes across workspaces).
- The narrated deck, a short slide version of the same arc, for the founder who prefers to skim.
- The note to Jake Stauch, under ~150 words, naming the role Software Engineer, Agent Systems,
  referencing his "Automation Engineer" post, linking the repo and the video, and framing this as
  the evaluation discipline Chetan already built at rag-data-plane, pointed at enterprise agents.

The note's exact draft lives in `docs/SHOWCASE.md` so it can be iterated without touching this brief.

Timeline. Three days of build, day four to record and send.

---

## 10. Decisions and remaining open items

Owner answers captured 2026-12-11. These are resolved and should not be reopened.

1. Instance access. No Serval trial or workspace. Build and demo on the mock transport only.
   Live mode is written to the documented shapes but not tested against a real tenant.
2. Language. Python 3.12 with uv, reusing rag-data-plane patterns. TypeScript is out.
3. Showcase. Static HTML Scorecard on GitHub Pages for the new repo, linked from the existing
   chetanchandane.github.io. A narrated deck is also wanted, built with the visualize and
   presentations skills alongside a 3 to 4 minute screen recording.
4. Judge cost. A paid LLM judge is approved with a hard ceiling of $10 per full run. The harness
   estimates cost up front and refuses to exceed it.
5. First-demo scope. Keep the MVP to answerable, unanswerable, action, and should-escalate.
   Adversarial and fix drafting land in M7.
6. Timeline. Three days of build, day four to record and send.
7. Repo name. Provisional serval-agent-eval, public under chetanchandane. The owner will confirm
   the exact name. If it changes, update the README, the Pages URL, and this brief.

Still open:

- Confirm the final repo name (the only outstanding item).
- Confirm the judge provider and model when M5 starts, subject to the $10 ceiling.

