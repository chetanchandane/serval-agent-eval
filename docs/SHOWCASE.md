# Showcase plan

How the work is presented so a hiring manager never stares at a terminal. Produced entirely from a
committed run JSON. See BUILD_BRIEF section 8 for the full rationale, and OUTREACH.md for the
recording script, deck outline, and the note to the founder.

## Artefacts

1. **Scorecard** - one self-contained HTML file (`report/scorecard.html`) with a headline metric
   row, per-class pass rates, failure clusters, and a run-to-run trend line. Published to GitHub
   Pages as `index.html`.
2. **Replay viewer** - a tab in the Scorecard: request-as-chat, citation chips, a decision badge,
   and a per-request pass or fail verdict.
3. **README hero GIF** - a run progressing and a metric dropping below the gate (`docs/hero.gif`).
4. **Deck** - `docs/deck.html`, a self-contained nine-slide deck of the same arc. Arrow keys,
   space, Home/End, dot navigation, hash deep links (`#1`..`#9`), and `n` to toggle speaker notes.
5. **Narrated recording** - a 3 to 4 minute screen capture. Script in `docs/OUTREACH.md`.

## Hosting

- Scorecard: https://chetanchandane.github.io/serval-agent-eval/ (Pages workflow on every push).
- Linked from the personal site as flagship project 01, with a Live Scorecard button.

## The note to the founder

The note lives in `docs/OUTREACH.md` so it can be iterated without touching this file. Every
number in it is traced to a committed run.
