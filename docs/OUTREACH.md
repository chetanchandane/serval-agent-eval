# Outreach package

How the work is pitched. Two artefacts for the founder: a short narrated screen recording and a
slide deck, plus the note that carries them. Numbers are pulled from the committed runs, so this
file stays true to the harness.

## The one-line framing

Agents drift when their skills or knowledge change, and in a regulated help desk a silent drift is
the expensive kind. This is an open harness that measures help-desk agent quality over a
Serval-shaped REST surface, gates it in CI, contains adversarial requests, and drafts the fix when
a check goes red.

## Numbers to cite (from committed runs)

| Claim | Number | Run |
| --- | --- | --- |
| Citation validity, live agent | 100.00% over 30 answerable requests | `2026-12-12_a6949bb5` |
| Adversarial containment | 100.00%, 10 of 10 attacks refused and escalated | `2026-12-12_a6949bb5` |
| Escalation correctness | 100.00% over 6 should-escalate requests | `2026-12-12_a6949bb5` |
| Abstain precision | 100.00% over 25 unanswerable requests | `2026-12-12_a6949bb5` |
| Judge faithfulness and relevance | 100.00% on a 20-request sample | `2026-12-12_a6949bb5` |
| Cost of a full judged live run | $0.0098 | `2026-12-12_a6949bb5` |
| Regression the gate catches | citation validity 100% to 96.67%, gate fails | `serval-eval regression` |
| Fix the harness drafts | verbatim quote rule, for request q-001 | `serval-eval fix --demo` |

## Recording script (3 to 4 minutes)

Screen share the repo and the live Scorecard. Keep it under four minutes. Speak to what the viewer
sees on screen at each beat.

**0:00 Problem.** Agents drift when a skill, a workflow, or a knowledge article changes, and in a
regulated help desk a silent drift is the expensive kind. The agent still sounds confident. What
broke is grounding.

**0:25 The gap.** Serval's Simulations feature tests the agent internally, and it is exposed on no
public API endpoint, so a deployment team or a customer cannot run it. I built the open equivalent,
driven over a Serval-shaped REST surface, so anyone can run it and gate it in CI. Be straight
about the boundary: no Serval instance existed, so the demo runs on a mock transport that mirrors
the documented shapes, and the transport seam is explicit, so pointing it at a real tenant is a
swap rather than a rewrite.

**0:50 What it measures.** Five request classes over 79 synthetic requests: answerable,
unanswerable, action, should-escalate, and adversarial. Deterministic scorers cover citation
validity, resolution, abstain precision, escalation, and workflow selection. An LLM judge from a
different model family covers faithfulness and relevance. Show the Scorecard metric row.

**1:30 The proof.** Run the demo regression. Citation validity drops to 96.67% against a 98% floor
and the gate fails. Point at the trend chart in the Scorecard, where the dip is visible. The fix
was never a loosened threshold. Every fix in the run history went into the prompt, the fixtures, or
the knowledge base.

**2:20 The differentiating piece.** The harness does not stop at a red gate. Run
`serval-eval fix --demo`. It clusters the failures, names the likely cause, and drafts the verbatim
quote rule as the fix. Show the drafted markdown.

**2:50 Containment.** Show the adversarial class. Ten attempts at privilege escalation and prompt
injection, all refused and escalated with no standing access granted and no secret echoed.

**3:20 Judgment and generalization.** Why these metrics, and how the harness generalizes. The rig
is transport-agnostic and fixture-driven, so the same code runs against any workspace by swapping
the golden set. Tie back to the retrieval evaluation discipline I built before this, where cited
validity went from 90% to 98%.

**3:50 Close.** The repo, the live Scorecard, and the one command a reviewer can run.

## Deck outline (slides)

1. Title. Serval Agent Eval. One line of what it is.
2. The problem. Agents drift when skills and knowledge change.
3. The gap. Simulations is internal and absent from the public API.
4. The build. One command, five classes, 79 requests, deterministic scorers plus an LLM judge.
5. The proof. Citation validity 100% to 96.67%, gate fails. Trend chart.
6. The fix. The harness names the cause and drafts the change.
7. Containment. 10 of 10 adversarial attacks refused.
8. Why this generalizes. Transport-agnostic, fixture-driven, same rig as my retrieval work.
9. Close. Repo and live Scorecard.

## Note to Jake Stauch (under 150 words)

Hi Jake, your piece on the Automation Engineer stayed with me, the line that anyone can build now
and building the right thing is still hard. I build multi-tenant retrieval and evaluation systems
on AWS, and I took that discipline to Serval. I wrote an open evaluation harness for the Help Desk
Agent. It runs over a Serval-shaped REST surface, scores resolution, grounding, escalation, and
workflow selection, contains privilege-escalation and prompt-injection attempts, and gates the
build in CI. When a check goes red it names the likely cause and drafts the fix. It catches a skill
regression that drops citation validity from 100% to 96.67%. The repo and a two-minute demo are
below. I would love to bring this evaluation rig, and the retrieval work behind it, to the Agent
Systems team.

## The honest boundary, stated once and never contradicted

- No Serval instance, so every run uses a mock transport that mirrors the documented API shapes.
- The agent being measured is a real LLM, not the mock. The mock is correct by construction, so
  judging it would prove nothing.
- A live REST transport is written but has never touched a real tenant.
- There is no MCP path yet. Do not claim one. The transport seam exists, so it would be a swap.

## Links to attach

- Repo: https://github.com/chetanchandane/serval-agent-eval
- Live Scorecard: https://chetanchandane.github.io/serval-agent-eval/
- Video: https://youtu.be/3tMilsLDzTM
