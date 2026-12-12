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


def answer_request(fixtures: Fixtures, request) -> AgentTurn:
    """Produce a deterministic agent turn for a fixture request."""
    if request.cls == "answerable":
        doc_id = request.expected_citation
        quote = _doc_quote(fixtures, doc_id, request.request)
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

