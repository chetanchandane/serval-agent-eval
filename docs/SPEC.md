# SPEC

Design of `serval-agent-eval`. The authoritative scope and milestones are in
[`BUILD_BRIEF.md`](BUILD_BRIEF.md); this file holds the concrete design as it firms up.

Status: in progress (M0).

## Components

- `client.py` — thin REST client for `https://public.api.serval.com`. Auth via org- or
  workspace-scoped API key from the environment. Typed errors, bounded retries, no secrets in logs.
- `mcp_client.py` — planned MCP path, so at least one code path can run through the MCP server.
  Not built yet; no MCP path exists in the code. See `docs/architecture.html` for the status of
  every component.
- `mock` transport — serves the documented API shapes deterministically so the whole pipeline runs
  with no instance. The default demo path.
- `runner.py` — create ticket, trigger agent, poll to completion, capture transcript and actions.
- `fixtures.py` — load the synthetic corpus and request suite; optionally seed a workspace.
- `scorers/deterministic.py` — resolution, citation validity, abstain precision, escalation,
  tool selection.
- `scorers/judge.py` — faithfulness and answer relevance, different model family, budget-capped.
- `gate.py` — compare a run to the committed baseline in `eval/gate.json`.
- `report.py` — emit the run JSON and a self-contained HTML Scorecard.
- `fixdraft.py` — cluster failures and draft a proposed fix (skill, knowledge, workflow, or prompt).

## Request classes

answerable, action, unanswerable, should-escalate, adversarial.

## Out of scope

Retrieval, embeddings, vector search, ingestion, a Serval clone, private endpoints.

