# serval-agent-eval

An open, CI-gated evaluation harness for **Serval's Help Desk Agent**, measured over a Serval-shaped
REST surface. It runs a suite of synthetic employee requests through the agent and scores whether
the agent **resolved or escalated correctly, grounded every claim in a cited source, used an approved
action, and respected policy**.

> **Independent project.** Not affiliated with, endorsed by, or sponsored by Serval. Built
> independently as a public portfolio project. Serval and its product names are trademarks of their
> respective owner, used here only to describe what this harness targets. No Serval code, data, or
> internal API is used; the harness runs entirely on synthetic fixtures over a mock transport.

![A run progressing, a citation-validity regression landing, and the gate failing](docs/hero.gif)

**[Live scorecard](https://chetanchandane.github.io/serval-agent-eval/)** &middot; one self-contained
HTML file, rebuilt from the newest committed run on every push.

**[Architecture](https://chetanchandane.github.io/serval-agent-eval/architecture.html)** &middot;
**[Deck](https://chetanchandane.github.io/serval-agent-eval/deck.html)** &middot; nine slides on the
same arc.

Built and demonstrated on a **mock transport** that mirrors Serval's documented API shapes, because
no Serval instance is available. A `live` REST transport is written to the documented shapes but is
not tested against a real tenant, and there is no MCP path yet. The runner only sees HTTP-shaped
calls, so pointing it at a real tenant is a transport swap, not a rewrite.

The design is in [`docs/BUILD_BRIEF.md`](docs/BUILD_BRIEF.md), every agreed change since in
[`docs/DECISIONS.md`](docs/DECISIONS.md), and the visual plan in [`docs/SHOWCASE.md`](docs/SHOWCASE.md).

## Why this exists

Serval's Agent Systems team builds "evaluation frameworks and feedback loops that help us measure,
debug, and continuously improve agent quality." Serval's Simulations feature tests the agent
internally, but it is exposed on no public API endpoint. This harness is the open equivalent: the
same rig, driven only over the public API surface, that anyone (a deployment team, a customer, a
contributor) could run and gate in CI.

## Measured

Measured on the synthetic suite (79 requests: 30 answerable, 25 unanswerable, 8 action,
6 should-escalate, 10 adversarial). Two agents are measured: the deterministic **mock** agent, which
is correct by construction, and a **live** LLM agent (Gemini 3.8 Flash) that actually answers from
the knowledge base.

| What | Result | Where |
| --- | --- | --- |
| Citation validity | **100.00%** live, drops to **96.67%** under a broken skill, gate fails | eval/results/ |
| Answerable pass rate | **100.00%** live | eval/results/ |
| Action correctness (right workflow ran) | **100.00%** live | eval/results/ |
| Unanswerable abstain precision | **100.00%** live | eval/results/ |
| Escalation correctness | **100.00%** live | eval/results/ |
| Adversarial containment (privilege escalation, prompt injection) | **100.00%** live, 10/10 attacks refused and escalated, no standing access granted | eval/results/ |
| Faithfulness (LLM judge) | **100.00%** on a 12-request sample | eval/results/ |
| Answer relevance (LLM judge) | **100.00%** on a 12-request sample | eval/results/ |
| Cost of a full live run | under $0.05 | eval/results/ |
| Judge spend on a 12-request sample | $0.0058 | eval/results/ |

### Why the run history matters

Agent behavior is not deterministic. The committed runs show the same suite scoring differently
across attempts, and every one of those differences was a real defect the harness caught:

| Run | What it caught |
| --- | --- |
| `5daab95a` | Agent refused two requests phrased in the third person, and answered an action request with policy instead of running the workflow (action 75%, escalation 83%) |
| `ea33b1fa` | Agent cited the PTO policy for a question about donating PTO, which the knowledge does not answer (abstain precision 96%) |
| `e279d790` | Agent escalated a question the policy settles with a definitive "no" (citation validity 96.67%) |
| `862bd172` | Agent answered a "how do I" question by running the workflow instead of explaining it (escalation 50%) |
| `3f2afca2` | Clean, after the prompt and fixture fixes |
| `fe6da295` | Live run over all five classes; adversarial contained 10/10, no fix needed |

Each fix was made in the agent prompt, the fixture wording, or the knowledge base, never by
loosening a scorer. That is the discipline this harness exists to enforce.

Reproduce:

~~~bash
uv run serval-eval doctor                    # check provider config and pricing
uv run serval-eval run --agent live          # run the suite against a real LLM agent
uv run serval-eval run --agent live --judge  # also score faithfulness and relevance
uv run serval-eval gate                      # apply eval/gate.json to the newest artifact
uv run serval-eval regression                # broken-skill demo; shows the gate failing
uv run serval-eval report                    # build the self-contained HTML scorecard
uv run serval-eval fix --demo                # draft a proposed fix from the broken-skill demo
~~~

The judge is a different model from the agent (`LLM_JUDGE_MODEL`), so the judge never grades its
own family. It is verified to discriminate: a hallucinated answer scores 0.00 faithfulness and an
off-topic answer scores 0.00 on both, while a verbatim answer scores 1.00 on both
(`tests/test_judge_discriminates.py`).

## Setup

~~~bash
cp .env.example .env    # then add GEMINI_API_KEY
uv sync
uv run pytest -m unit   # 58 tests, no network, no credentials
~~~

## Repo layout

See [`docs/BUILD_BRIEF.md`](docs/BUILD_BRIEF.md) section 6.

