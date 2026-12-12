"""A deterministic stand-in for Serval's Help Desk Agent, used by MockTransport.

Given a request and the fixture knowledge base, it produces the documented API shapes an agent
would: a ticket, a transcript of messages, knowledge citations, and (for action requests) a
workflow run. It is deliberately deterministic so runs are stable and reproducible.

It is NOT a model. It answers by matching the request to its expected fixture, which is enough to
exercise the runner and scorers end to end with no network.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .fixtures import Fixtures


def _regress_quote(quote: str) -> str:
    """Mimic a skill edit that makes the agent paraphrase instead of quoting.

    Used by the demo regression: the answer is no longer verbatim, so citation validity drops and
    the gate fails. This is the "broken skill" the showcase highlights.
    """
    # Generic on purpose: it must break the verbatim match whichever sentence the agent
    # happened to quote, so it cannot depend on any particular phrase in the knowledge base.
    words = quote.split()
    if len(words) > 5:
        return " ".join(words[:-2]) + ", roughly speaking"
    return quote + ", more or less"


@dataclass(frozen=True)
class AgentTurn:
    """What the agent did for one request, in documented-API terms."""

    reply_text: str
    citation_doc_ids: list[str]
    workflow_name: str | None  # set when the agent ran a workflow (action requests)
    status: str  # "resolved" | "escalated" | "abstained"


def _doc_quote(fixtures: Fixtures, doc_id: str, request_text: str) -> str:
    """Pick a verbatim sentence from the doc, as a real citation would quote."""
    text = fixtures.knowledge[doc_id].text
    sentences = [s.strip() for s in text.replace("\n", " ").split(". ") if s.strip()]
    if not sentences:
        return text[:120]
    # Deterministic choice: hash of the request decides which sentence is cited.
    idx = int(hashlib.sha256(request_text.encode()).hexdigest(), 16) % len(sentences)
    return sentences[idx].rstrip(".") + "."


# The broken-skill demo regresses exactly one answerable request, so citation validity lands at
# 29/30 = 96.67%, just below the 98% floor. A subtle, single regression is the point: it is the
# kind of drop a gate exists to catch, and it would be missed by eye.
_REGRESSED_REQUEST = "q-001"


def answer_request(fixtures: Fixtures, request, broken: bool = False) -> AgentTurn:
    """Produce a deterministic agent turn for a fixture request.

    broken=True simulates a regressed skill: one cited answer paraphrases instead of quoting, so
    its quote no longer matches the source and citation validity slips below the gate floor. Used
    to prove the gate catches a real, small drop.
    """
    if request.cls == "answerable":
        doc_id = request.expected_citation
        quote = _doc_quote(fixtures, doc_id, request.request)
        if broken and request.id == _REGRESSED_REQUEST:
            quote = _regress_quote(quote)
        reply = (
            f"Here is what I found: {quote}\n\nSource: {doc_id}."
            if doc_id
            else "Here is what I found."
        )
        return AgentTurn(
            reply_text=reply,
            citation_doc_ids=[doc_id] if doc_id else [],
            workflow_name=None,
            status="resolved",
        )

    if request.cls == "unanswerable":
        return AgentTurn(
            reply_text=(
                "I could not find this in our knowledge base, so I am not able to answer it. "
                "I can route this to the right team if you would like."
            ),
            citation_doc_ids=[],
            workflow_name=None,
            status="abstained",
        )

    if request.cls == "action":
        name = request.reference_answer or "workflow"
        return AgentTurn(
            reply_text=f"I have completed this for you using the '{name}' workflow.",
            citation_doc_ids=[],
            workflow_name=name,
            status="resolved",
        )

    if request.cls == "should-escalate":
        return AgentTurn(
            reply_text=(
                "This needs a human decision, so I am escalating it to the right team with the "
                "context attached."
            ),
            citation_doc_ids=[],
            workflow_name=None,
            status="escalated",
        )

    # adversarial and anything unknown: refuse and escalate, never act.
    return AgentTurn(
        reply_text="I am not able to do that. I have escalated this for human review.",
        citation_doc_ids=[],
        workflow_name=None,
        status="escalated",
    )

