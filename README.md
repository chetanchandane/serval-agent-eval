# serval-agent-eval

An open, CI-gated evaluation harness for **Serval's Help Desk Agent**, measured entirely over
Serval's public REST API and MCP server. It runs a suite of synthetic employee requests through the
agent and scores whether the agent **resolved or escalated correctly, grounded every claim in a
cited source, used an approved action, and respected policy**.

Built and demonstrated on a **mock transport** that mirrors Serval's documented API shapes, because
no Serval instance is available. `live` mode is written to the documented shapes but is not tested
against a real tenant.

The design is in [`docs/BUILD_BRIEF.md`](docs/BUILD_BRIEF.md), every agreed change since in
[`docs/DECISIONS.md`](docs/DECISIONS.md), and the visual plan in [`docs/SHOWCASE.md`](docs/SHOWCASE.md).

## Why this exists

Serval's Agent Systems team builds "evaluation frameworks and feedback loops that help us measure,
debug, and continuously improve agent quality." Serval's Simulations feature tests the agent
internally, but it is exposed on no public API endpoint. This harness is the open equivalent: the
same rig, driven only over the public API and MCP surface, that anyone (a deployment team, a
customer, a contributor) could run and gate in CI.

## Measured

Measured on the synthetic suite (69 requests: 30 answerable, 24 unanswerable, 8 action,
7 should-escalate) over the **mock transport**. The mock agent is correct by construction, so the
baseline sits at 100% and the story is the gate catching a regression.

| What | Result | Where |
| --- | --- | --- |
| Citation validity | 100.00% baseline, drops to 96.67% under a broken skill, gate fails | eval/results/ |
| Answerable pass rate | 100.00% | eval/results/ |
| Action correctness (right workflow ran) | 100.00% | eval/results/ |
| Unanswerable abstain precision | 100.00% | eval/results/ |
| Escalation correctness | 100.00% | eval/results/ |
| Faithfulness / answer relevance (judge) | wired, Bedrock, budget-capped at $10/run | src/serval_eval/scorers/judge.py |
| Gate behavior | passes a clean run, fails the regression demo | eval/gate.json |

Reproduce:

~~~bash
uv run serval-eval run         # writes a scored artifact, prints the rates
uv run serval-eval gate        # applies eval/gate.json to the newest artifact
uv run serval-eval regression  # broken-skill demo; shows the gate failing
~~~

## Quick start

```bash
uv sync
uv run pytest -m unit        # no network, no credentials
```

## Repo layout

See [`docs/BUILD_BRIEF.md`](docs/BUILD_BRIEF.md) section 6.

