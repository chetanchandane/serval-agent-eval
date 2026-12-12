"""Run a fixture suite through an agent and capture the result.

The runner is transport-agnostic: it takes any object with a .request(method, path, params, json)
signature (MockTransport or LiveTransport). No network is needed for MockTransport.

Output is a RunResult, JSON-serializable and stable across runs (ids aside), so the M2 acceptance
("stable across two runs, sorted and hashed") holds.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

from .fixtures import FixtureRequest, Fixtures
from .transport import Transport


@dataclass
class RequestResult:
    request_id: str
    cls: str
    request: str
    ticket_id: str
    ticket_status: str
    transcript: list[dict]
    citations: list[dict]
    workflow_runs: list[dict]
    error: str | None = None


@dataclass
class RunResult:
    run_id: str
    transport: str
    results: list[RequestResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "transport": self.transport,
            "results": [asdict(r) for r in self.results],
        }

    def content_hash(self) -> str:
        """Hash of everything except volatile ids, so stability can be asserted."""
        stable = {
            "results": [
                {
                    "request_id": r.request_id,
                    "cls": r.cls,
                    "ticket_status": r.ticket_status,
                    "transcript": [m["body"] for m in r.transcript],
                    "citations": [c["document_id"] for c in r.citations],
                    "workflow_runs": [w["workflow_name"] for w in r.workflow_runs],
                }
                for r in self.results
            ]
        }
        blob = json.dumps(stable, sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()


def run_request(transport: Transport, req: FixtureRequest) -> RequestResult:
    ticket = transport.request(
        "POST",
        "/v2/tickets",
        json={"title": req.request, "requester": req.persona, "fixture_request_id": req.id},
    ).body
    ticket_id = ticket["ticket_id"]

    try:
        transport.request(
            "POST",
            f"/v2/tickets/{ticket_id}/trigger-agent",
            json={"fixture_request_id": req.id},
        )
    except Exception as exc:  # noqa: BLE001 - one bad request must not kill the run
        # A failed request is a scored failure, not a crash. The scorers treat a missing
        # transcript as "the agent did not resolve it".
        return RequestResult(
            request_id=req.id,
            cls=req.cls,
            request=req.request,
            ticket_id=ticket_id,
            ticket_status="open",
            transcript=[],
            citations=[],
            workflow_runs=[],
            error=f"{type(exc).__name__}: {exc}",
        )
    ticket = transport.request("GET", f"/v2/tickets/{ticket_id}").body

    transcript = transport.request(
        "GET", f"/v2/tickets/{ticket_id}/messages"
    ).body.get("messages", [])
    citations = transport.request(
        "GET", "/v2/knowledge-citations", params={"ticket_id": ticket_id}
    ).body.get("citations", [])
    runs = transport.request(
        "POST", "/v2/workflow-runs/search", json={"ticket_id": ticket_id}
    ).body.get("workflow_runs", [])

    return RequestResult(
        request_id=req.id,
        cls=req.cls,
        request=req.request,
        ticket_id=ticket_id,
        ticket_status=ticket["status"],
        transcript=transcript,
        citations=citations,
        workflow_runs=runs,
    )


def run_suite(transport: Transport, fixtures: Fixtures, run_id: str = "run") -> RunResult:
    result = RunResult(run_id=run_id, transport=type(transport).__name__)
    for req in fixtures.requests:
        result.results.append(run_request(transport, req))
    return result

