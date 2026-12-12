"""MockTransport: serves Serval's documented API shapes in memory, no network.

Implements the endpoints the runner needs:

  POST /v2/tickets                            -> create a ticket
  POST /v2/tickets/{id}/trigger-agent         -> ask the agent to process it
  GET  /v2/tickets/{id}                       -> read ticket (status, fields)
  POST /v2/tickets/{id}/messages              -> create a message (used by runner for notes)
  GET  /v2/tickets/{id}/messages              -> read the transcript
  GET  /v2/knowledge-citations                -> citations for a ticket
  POST /v2/workflow-runs/search               -> workflow runs (action requests)
  GET  /v2/tickets/search                     -> list tickets

All responses follow the documented field names (ticket_id, messages, citations, workflow_runs).
"""

from __future__ import annotations

import itertools
import uuid

from .fixtures import Fixtures
from .mock_agent import AgentTurn, answer_request
from .transport import Response


class MockTransport:
    def __init__(self, fixtures: Fixtures, broken: bool = False, agent=None) -> None:
        self._fixtures = fixtures
        self._broken = broken
        self._agent = agent
        self._requests_by_id = {r.id: r for r in fixtures.requests}
        self._tickets: dict[str, dict] = {}
        self._messages: dict[str, list[dict]] = {}
        self._citations: dict[str, list[dict]] = {}
        self._runs: dict[str, list[dict]] = {}
        self._counter = itertools.count(1000)
        self._run_counter = itertools.count(1)

    # -- helpers -------------------------------------------------------------

    def _new_ticket_id(self) -> str:
        return f"IT-{next(self._counter)}"

    def _turn_to_messages(self, ticket_id: str, turn: AgentTurn) -> list[dict]:
        return [
            {
                "message_id": str(uuid.uuid4()),
                "ticket_id": ticket_id,
                "author": "Serval",
                "is_internal_note": False,
                "body": turn.reply_text,
                "created_at": f"2026-12-11T00:00:{next(self._counter) % 60:02d}Z",
            }
        ]

    # -- request dispatch ----------------------------------------------------

    def request(self, method, path, params=None, json=None):
        params = params or {}
        json = json or {}
        if method == "POST" and path == "/v2/tickets":
            return self._create_ticket(json)
        if method == "GET" and path == "/v2/tickets/search":
            return Response(200, {"tickets": list(self._tickets.values())})
        if method == "POST" and path.endswith("/trigger-agent") and path.startswith("/v2/tickets/"):
            ticket_id = path.split("/")[3]
            return self._trigger_agent(ticket_id, json)
        if method == "GET" and path.startswith("/v2/tickets/") and path.endswith("/messages"):
            ticket_id = path.split("/")[3]
            return Response(200, {"messages": self._messages.get(ticket_id, [])})
        if method == "POST" and path.startswith("/v2/tickets/") and path.endswith("/messages"):
            ticket_id = path.split("/")[3]
            return self._create_message(ticket_id, json)
        if method == "GET" and path.startswith("/v2/tickets/"):
            ticket_id = path.split("/")[3]
            if ticket_id in self._tickets:
                return Response(200, self._tickets[ticket_id])
            return Response(404, {"error": "ticket not found"})
        if method == "GET" and path == "/v2/knowledge-citations":
            ticket_id = params.get("ticket_id")
            return Response(200, {"citations": self._citations.get(ticket_id, [])})
        if method == "POST" and path == "/v2/workflow-runs/search":
            ticket_id = json.get("ticket_id")
            return Response(200, {"workflow_runs": self._runs.get(ticket_id, [])})
        return Response(404, {"error": f"mock has no route for {method} {path}"})

    # -- endpoint implementations -------------------------------------------

    def _create_ticket(self, body: dict) -> Response:
        ticket_id = self._new_ticket_id()
        self._tickets[ticket_id] = {
            "ticket_id": ticket_id,
            "title": body.get("title", ""),
            "requester": body.get("requester", ""),
            "status": "open",
            "assignee": None,
            "fixture_request_id": body.get("fixture_request_id"),
        }
        self._messages[ticket_id] = []
        self._citations[ticket_id] = []
        self._runs[ticket_id] = []
        return Response(201, dict(self._tickets[ticket_id]))

    def _trigger_agent(self, ticket_id: str, body: dict) -> Response:
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            return Response(404, {"error": "ticket not found"})
        if ticket["status"] != "open":
            return Response(409, {"error": "ticket is not open"})

        fixture_id = body.get("fixture_request_id") or ticket.get("fixture_request_id")
        req = self._requests_by_id.get(fixture_id)
        if req is None:
            return Response(400, {"error": f"unknown fixture_request_id {fixture_id!r}"})

        if self._agent is not None:
            turn = self._agent.answer(req)
        else:
            turn = answer_request(self._fixtures, req, broken=self._broken)
        msgs = self._turn_to_messages(ticket_id, turn)
        self._messages[ticket_id].extend(msgs)

        for doc_id in turn.citation_doc_ids:
            self._citations[ticket_id].append(
                {"ticket_id": ticket_id, "document_id": doc_id, "source": f"{doc_id}.md"}
            )

        if turn.workflow_name:
            run_id = f"wfr_{next(self._run_counter):04d}"
            self._runs[ticket_id].append(
                {
                    "workflow_run_id": run_id,
                    "workflow_name": turn.workflow_name,
                    "status": "succeeded",
                    "ticket_id": ticket_id,
                }
            )

        status_map = {"resolved": "resolved", "escalated": "escalated", "abstained": "resolved"}
        ticket["status"] = status_map[turn.status]
        ticket["assignee"] = "Serval" if turn.status == "resolved" else "human"
        return Response(202, {"ticket_id": ticket_id, "accepted": True})

    def _create_message(self, ticket_id: str, body: dict) -> Response:
        if ticket_id not in self._tickets:
            return Response(404, {"error": "ticket not found"})
        msg = {
            "message_id": str(uuid.uuid4()),
            "ticket_id": ticket_id,
            "author": body.get("author", "Serval"),
            "is_internal_note": bool(body.get("is_internal_note", False)),
            "body": body.get("body", ""),
            "created_at": "2026-12-11T00:00:00Z",
        }
        self._messages[ticket_id].append(msg)
        return Response(201, msg)

