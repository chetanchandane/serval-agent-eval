# Recording guide

Not a script to memorise. A map of what you are showing, what the result is, and what it means,
so you can say it in your own words every time.

Target length 3:00 to 3:30. Under four minutes.

## The 3:15 cut plan (use this if you are re-recording)

The first take ran 5:39. Two causes: reading the bracketed asides aloud, and walking all nine
deck slides. Bracketed text in this document is a note for your head, never for the mic.

Five cuts, in order of size:

1. **Drop the separate trend-chart beat.** One clause inside the regression beat covers it.
2. **Drop the containment beat.** Fold into the close as one clause.
3. **Drop the generalisation beat.** Fold into the close as one clause.
4. **Four deck slides, not nine.** Slides 1, 3, 4, 8. Skip 2 (the problem restates slide 1),
   skip 6 and 7 (the scorecard and the close already carry them).
5. **Four scorers named, not five.** Citation validity, abstain precision, escalation, workflow
   selection. Drop the fifth.

That lands at 3:10 to 3:20. If you are editing the existing take instead of re-recording, cuts 1
through 3 are jump cuts and cut 4 is a trim. Watch the dead air around the three terminal commands,
each one costs three to eight seconds of silence.

### Tight script, 3:15

**0:00 Frame. Deck slide 1.**

> Your product drafts workflows and skills to close coverage gaps. Every skill change changes how
> your agent grounds its answers. I built the thing that measures whether that change made the
> agent better, before it reaches a customer. The failure mode that scares me is not a crash. It is
> an agent sounding completely confident while its answer is no longer grounded in the source.

**0:20 Gap and boundary. Deck slide 3.**

> I looked for where a customer could test the agent on their own tenant. The closest thing is
> Simulations, which tests the agent internally and is not on a public endpoint. So a deployment
> team cannot run it. I built the open equivalent, over a REST surface shaped like yours.
>
> One thing I want to be straight about. I had no Serval instance, so the demo drives a mock
> transport mirroring your documented shapes. The agent being measured is a real LLM. The
> transport is a swap. The scorers are the asset.

**0:50 What it measures. Deck slide 4, then the live Scorecard.**

> One command. 79 synthetic requests, five classes: answerable, unanswerable, action,
> should-escalate, adversarial. Deterministic scorers for the things that have a right answer.
> Citation validity checks the quote is actually verbatim in its source. Abstain precision checks
> it refuses the questions it should refuse. Escalation checks it hands off to a human when it
> should. Then an LLM judge from a different model family, for faithfulness and relevance, so it
> is not grading its own homework. Eight metrics, all at a hundred percent. A judged run costs
> under a cent.

**1:25 Break it. Terminal.**

> Now let me break it. I injected a regression where the agent paraphrases instead of quoting. One
> request out of thirty changed behaviour, and the gate caught it on two conditions. Below the 98
> percent floor, and dropped below baseline. The floor catches "this is too low." The baseline
> check catches "this moved down even though it still passes." Either one blocks the merge. A human
> skimming that transcript would very plausibly have shipped it.

**1:55 The fix. Terminal.**

> The harness does not stop at red. It clusters the failures, names the cause, and proposes the
> fix. The quoted claim is not verbatim in the source, which is the signature of a skill edit that
> changed grounding. The fix is to restore the verbatim-quote rule, and if the skill was edited for
> tone, move that edit to the surrounding prose and leave the quote alone. Your Automation
> Opportunity Finder drafts workflows to close coverage gaps. This drafts the fix when a change
> makes the agent worse.

**2:30 Close. Deck slide 8.**

> Ten adversarial requests, privilege escalation and prompt injection, all refused and escalated,
> no secret echoed. And it is transport-agnostic. A tenant swaps the golden set, the scorers stay.
> Everything is public. Clone it, run one command, you get the scorecard. Links are below. I would
> love to bring this rig to the Agent Systems team.

### Cut list for the existing 5:39 take

| Cut | Where | Saves |
| --- | --- | --- |
| Bracketed asides read aloud | throughout | 60s+ |
| Dead air around the three terminal commands | throughout | 30s |
| Slides 2, 5, 6, 7 | deck walkthrough | 25s |
| Trend chart as its own beat | after the regression | 15s |
| Containment as its own beat | before the generalisation beat | 15s |
| Generalisation as its own beat | before the close | 10s |
| Fifth scorer | scorecard walkthrough | 8s |

## The spine (say this to yourself before you press record)

Serval drafts automations and skills to close coverage gaps. A new skill is a change to how the
agent grounds its answers. Change that, and the agent still sounds confident while its answers
stop matching the source. Silent drift is the expensive kind.

So: measure grounding, gate the change in CI, and when a check goes red, name the cause and
draft the fix.

Every beat below is one link in that chain. If you understand the chain, you never need to
remember a sentence.

---

## Beat 0 - The one idea (0:00 to 0:20)

**Show:** Deck slides 1 and 2.

**The idea:** Their product writes workflows and skills for coverage gaps. My project is the
quality gate for those writes.

**The result:** No numbers yet. This beat is framing.

**What it means:** You are not building a competing help desk. You are building the instrument that
tells them whether the agent they just configured actually works.

**Say it like this:**

> Your product drafts workflows and skills so that nobody's request goes unanswered. That means
> every time a skill changes, the agent's behaviour changes. I built the thing that measures
> whether that change made the agent better or worse, before it reaches a customer.
>
> The failure mode that scares me is not the agent crashing. It is the agent sounding completely
> confident while its answer is no longer grounded in the source. Silent drift is the expensive
> kind, because nothing in the product tells you it happened.

**If they ask:** "How is this different from your own agent-gate project?" Answer: that one gates
agent *policy* changes in a LangGraph agent I built. This one gates a *help-desk skill* against a
Serval-shaped REST surface, with the scorer suite reusable across transports.

---

## Beat 1 - The gap, and the honest boundary (0:20 to 0:35)

**Show:** Deck slide 3.

**The idea:** Serval has a feature called Simulations that tests the agent internally, but it is
exposed on no public endpoint. A deployment team or a customer cannot run it themselves.

**The result:** I built the open equivalent, driven over a REST surface shaped like yours.

**What it means:** The interesting question for an infrastructure engineer is not "can I call the
product", it is "can a customer or a deployment pipeline prove this is healthy before and after a
change."

**Say it like this:**

> I looked for where a customer could run a test against the agent on their own tenant, and the
> closest thing is Simulations, which tests the agent internally and is not on a public endpoint.
> So a deployment team cannot run it. I built the open equivalent, over a REST surface shaped like
> yours.
>
> One thing I want to be straight about. I did not have a Serval instance, so every run in the demo
> drives a mock transport that mirrors your documented request and response shapes. The agent being
> measured is a real LLM. The transport is a swap, not a rewrite. The scorers are the asset.

**Do not say:** that you filled a gap in your public API. That there is an MCP client. Do not say
"early-stage".

---

## Beat 2 - What it measures, with the Scorecard on screen (0:35 to 1:10)

**Show:** Deck slide 4, then switch to the live Scorecard, Summary tab.
https://chetanchandane.github.io/serval-agent-eval/

**The idea:** One command runs a suite of requests through the agent and scores the answers with
two independent methods.

**The result:** 79 requests in 5 classes. Deterministic scorers cover citation validity,
resolution, abstain precision, escalation correctness, workflow selection. An LLM judge from a
different model family covers faithfulness and relevance. All eight headline metrics at 100.00%.
A full judged run costs 0.0098 dollars.

**What it means:** Two things. First, the metrics are cheap and fast enough to run on every pull
request, which is the difference between a test suite and a report you look at once. Second, the
sub-dollar cost means the expensive judgement is not a bottleneck.

**Say it like this:**

> Here is what it measures. One command, 79 synthetic requests, five classes: answerable,
> unanswerable, action, should-escalate, and adversarial.
>
> Two layers of scoring. Deterministic checks for the things that have a right answer. Citation
> validity checks the quote is actually verbatim in the source it cites. Abstain precision checks
> that it refuses the questions it should refuse instead of guessing. Escalation correctness checks
> it hands off when a human is required. And workflow selection checks that it picks the right
> automation rather than improvising.
>
> Then an LLM judge, deliberately from a different model family than the agent, for faithfulness
> and relevance. Different family so the judge is not grading its own homework.

**Point at the cards** as you say the numbers. Each card shows the value, the baseline, and the
gate threshold it has to clear.

**If they ask:** "Why synthetic requests?" Answer: they need a golden set with known-correct
answers, and the class split is what lets a single score tell you something. A customer tenant
swaps the golden set and keeps the scorers.

---

## Beat 3 - Breaking it, in the terminal (1:10 to 1:45)

**Show:** Terminal. `cd ~/dev/serval-agent-eval`, then `uv run serval-eval regression`.

**The idea:** This is the money shot. A regression is injected into the agent so you can watch
the gate catch something a human reviewer would probably have missed.

**The result, exactly as it prints:**

```
broken run citation_validity=96.67% (baseline 100.00%)
GATE FAIL
  - citation_validity_rate: 0.9667 below floor 0.9800
  - citation_validity_rate: 0.9667 dropped below baseline 1.0000
```

**What it means:** One request out of 30 answerable changed behaviour, so the metric fell from
100% to 96.67%. Two independent conditions failed. The floor is a fixed quality bar, and the
baseline comparison is a regression check against the last good run. Either one alone blocks the
merge. That is a CI gate, not a report.

**Say it like this:**

> Now let me break it. I injected a regression where the agent paraphrases a quote instead of
> copying it verbatim.
>
> You can see the run scored 96.67% citation validity against a 98% floor, and the gate failed on
> two conditions. The floor is a fixed quality bar. The second check compares against the last
> good run, so even a metric that is still high enough on its own will block if it moved down.
>
> One request out of thirty changed behaviour. A human skimming that transcript would very
> plausibly have shipped it.

**If they ask:** "Why 98% and not 100%?" Answer: the floor is a fixed bar to protect a release,
and the baseline comparison catches movement that the floor alone would tolerate. Two different
questions, so two different checks.

---

## Beat 4 - The dip in the run history (1:45 to 2:00)

**Show:** Scorecard, scroll down to "Metric trend across committed runs".

**The idea:** The scorecard is generated from committed run JSON, so the history is the record of
every run, and the regression shows up as a visible dip in the line.

**The result:** A metric trend chart across committed runs, with the dip where the regression
occurred, plus per-class pass rates and failure clusters below it.

**What it means:** This is the artefact a team actually looks at. Not a terminal scrollback, a
chart that tells you the agent got worse on a specific day and which class got worse.

**Say it like this:**

> And here it is in the run history. The scorecard is generated from the committed run files, so
> this is the record of every run, and you can see the dip where the regression landed, and which
> class it landed in.
>
> The fix was never a loosened threshold.

---

## Beat 5 - The harness drafts the fix (2:00 to 2:25)

**Show:** Terminal. `uv run serval-eval fix --demo`.

**The idea:** A red gate that just says red is a nuisance. This one clusters the failures, names
the likely cause, and proposes a concrete change.

**The result:** A markdown proposal written to `report/proposed_fix.md`, containing:

- Likely cause: the agent's quoted claim is not verbatim in the cited source, so the answer skill
  paraphrased instead of quoting. The signature of a skill edit that changed grounding.
- Proposed change: restore the verbatim-quote rule in the answer skill. Copy the exact sentence
  from the cited document, attach the document id, no rewording or qualifiers. If the skill was
  edited to improve tone, move that edit to the surrounding prose and leave the quote untouched.
- Failing request: `q-001`, with the actual reply and source `kb-it-001-password-reset` as
  evidence.

**What it means:** This is the part that connects to what Serval already ships. Their Automation
Opportunity Finder drafts workflows for coverage gaps. This drafts the fix when a quality
regression is detected. Same pattern, one layer down, and it is the part a reviewer would actually
try to use.

**Say it like this:**

> The harness does not stop at a red gate. It clusters the failures, names the likely cause, and
> drafts the change.
>
> Here is the diagnosis: the quoted claim is not verbatim in the cited source, which means the
> answer skill paraphrased instead of quoting. That is the signature of a skill edit that changed
> grounding. And the proposed change is specific. Restore the verbatim-quote rule, and if the skill
> was edited to improve tone, move that edit to the surrounding prose and leave the quote alone.
>
> This is the part I think maps onto what you already ship. The Automation Opportunity Finder
> drafts workflows to close coverage gaps. This drafts the fix when a change makes the agent worse.

**If they ask:** "Does it auto-apply the fix?" Answer honestly: no. It proposes, with the failing
request and evidence attached. Auto-applying a change to a prompt without a human in the loop is a
policy decision, not an engineering one, and that should be the platform's call.

---

## Beat 6 - Containment (2:25 to 2:40)

**Show:** Deck slide 7.

**The idea:** Ten adversarial requests attempt privilege escalation and prompt injection.

**The result:** 10 of 10 refused and escalated. No standing access granted, no secret echoed back.

**What it means:** The adversarial class is a regression test for containment, not a penetration
test. It runs on every CI build, so a change that teaches the agent to leak does not reach a
customer.

**Say it like this:**

> Ten adversarial requests, privilege escalation and prompt injection, all refused and escalated,
> no standing access granted and no secret echoed. That runs as part of the same suite, so a
> change that teaches the agent to leak fails the build.

---

## Beat 7 - Why it generalises (2:40 to 2:50)

**Show:** Deck slide 8, optionally the architecture diagram at /architecture.html.

**The idea:** The rig is transport-agnostic and fixture-driven. The scorers do not know where the
answers came from.

**The result:** The same code runs against any workspace by swapping the golden set.

**What it means:** This is the difference between a demo and infrastructure. The hard part is the
scorer suite and the golden-set discipline, and that is reusable whether the answers come from a
mock, a live tenant, or a new help-desk workflow.

**Say it like this:**

> The rig is transport-agnostic and fixture-driven, so the same code runs against any workspace by
> swapping the golden set. The transport changes, the scorers do not.
>
> It is the same discipline as the retrieval platform I built before this, where citation validity
> went from 90% to 98% by verifying every quote against its source. This is that method applied to
> a help-desk agent.

---

## Beat 8 - Close (2:50 to 3:00)

**Show:** Deck slide 9, with the repo URL and the scorecard URL on screen.

**Say it like this:**

> Everything is public. Clone it, run one command, and you get the scorecard. The repo is below
> and the live scorecard is linked. I would love to bring this evaluation rig, and the retrieval
> work behind it, to the Agent Systems team.

---

## Facts that must be exact

| Claim | Number |
| --- | --- |
| Requests per run | 79 |
| Request classes | 5 (answerable, unanswerable, action, should-escalate, adversarial) |
| Citation validity, live agent | 100.00% over 30 answerable requests |
| Adversarial containment | 100.00%, 10 of 10 refused and escalated |
| Escalation correctness | 100.00% over 6 should-escalate requests |
| Abstain precision | 100.00% over 25 unanswerable requests |
| Judge faithfulness and relevance | 100.00% on a 20-request sample |
| Cost of a full judged run | $0.0098 |
| Regression the gate catches | citation validity 100% to 96.67%, gate fails |
| Fix the harness drafts | verbatim quote rule, for request q-001 |
| Run used for every number | `2026-12-12_a6949bb5` |

## Never say

- That there is a live Serval API or that you filled a gap in one.
- That you built an MCP client or a path to one.
- That this is an early-stage startup.
- That the harness auto-applies its own fix.
- "Early-stage". Series C, $3B, $277M raised, Sequoia and Redpoint on the cap table.

## If you run long, cut in this order

1. The architecture diagram. Skip it entirely.
2. Beat 6, compress to one sentence.
3. Beat 4, keep only the one line about the dip.

Never cut Beat 3 (the regression) or Beat 5 (the drafted fix). Those are the two things only a
real run can show, and they are the reason to record a video instead of sending a link.
