# Proposed fix

Drafted from the broken-skill demo (M7 acceptance): the harness names the likely cause of the citation regression and proposes one fix.

## Skill edit — from check `citation_validity`

**Likely cause.** The agent's quoted claim is not verbatim in the cited source, which means the answer skill paraphrased instead of quoting. This is the signature of a skill edit that changed how the agent grounds its answers.

**Proposed change.** Restore the verbatim-quote rule in the answer skill: the agent must copy the exact sentence from the cited document and attach the document id, and must not reword, summarize, or append qualifiers to a quoted claim. If the skill was edited to improve tone, move that edit to the surrounding prose and leave the quote untouched.

**Failing requests (1).** `q-001`

**Evidence.**

- q-001: quote not found in cited source | reply: Here is what I found: IT will never ask for, roughly speaking

Source: kb-it-001-password-reset.
