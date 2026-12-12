# Showcase plan

How the work is presented so a hiring manager never stares at a terminal. Produced entirely from a
committed run JSON. See BUILD_BRIEF section 8 for the full rationale.

## Artefacts

1. **Scorecard** — one self-contained HTML file (`report/scorecard.html`) with headline metric row,
   metric-vs-baseline bars with the gate line, a resolve/escalate confusion matrix, per-class pass
   rates, a failure-cluster treemap, and a run-to-run trend line.
2. **Replay viewer** — request-as-chat, citation chips linking to sources, a tool-call timeline, a
   decision badge, and a good-vs-broken-skill diff for the demo.
3. **README hero GIF** — a run progressing and a metric dropping below the gate.
4. **Narrated deck** — a short slide version (visualize/presentations skills) plus a 3 to 4 minute
   screen recording.

## Hosting

GitHub Pages for the new repo, linked from chetanchandane.github.io.

## Outreach note to Jake Stauch (draft, under ~150 words)

> Hi Jake, your piece on the Automation Engineer stuck with me, the line that anyone can build now
> and building the right thing is still hard. I build multi-tenant retrieval and evaluation systems
> on AWS, and I took that discipline to Serval. I wrote an open evaluation harness for the Help Desk
> Agent that runs on your public API and MCP server, scores resolution, grounding, and policy
> compliance with a citation check on every answer, and gates the build in CI, the way I gate my own
> retrieval service. It catches a skill regression that drops citation validity from 98% to 93%.
> Two-minute demo and repo are linked below. I would love to bring this evaluation rig, and the
> retrieval work behind it, to the Agent Systems team.

TBD before sending: exact numbers from the real demo run, repo link, video link.

