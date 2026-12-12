"""M2 acceptance: the runner drives the mock transport and captures stable transcripts."""

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.mock_transport import MockTransport
from serval_eval.runner import run_suite

pytestmark = pytest.mark.unit


@pytest.fixture
def fixtures():
    return load_fixtures()


def test_run_suite_captures_transcript_and_citations(fixtures):
    run = run_suite(MockTransport(fixtures), fixtures)
    assert len(run.results) == len(fixtures.requests)

    for r in run.results:
        assert r.ticket_id.startswith("IT-")
        assert r.ticket_status in {"open", "resolved", "escalated"}
        assert r.transcript, f"{r.request_id} produced no transcript"

    answerable = [r for r in run.results if r.cls == "answerable"]
    assert all(r.citations for r in answerable), "answerable requests must produce citations"

    unanswerable = [r for r in run.results if r.cls == "unanswerable"]
    assert all(not r.citations for r in unanswerable)


def test_run_is_stable_across_two_runs(fixtures):
    h1 = run_suite(MockTransport(fixtures), fixtures).content_hash()
    h2 = run_suite(MockTransport(fixtures), fixtures).content_hash()
    assert h1 == h2, "content hash must be stable across runs"


def test_transcript_is_serializable(fixtures):
    run = run_suite(MockTransport(fixtures), fixtures)
    blob = run.to_dict()
    assert "results" in blob
    # round-trips through json without custom encoders
    import json

    json.dumps(blob)


def test_trigger_on_unknown_fixture_is_rejected(fixtures):
    t = MockTransport(fixtures)
    ticket = t.request(
        "POST", "/v2/tickets", json={"title": "x", "fixture_request_id": "nope"}
    ).body
    resp = t.request(
        "POST",
        f"/v2/tickets/{ticket['ticket_id']}/trigger-agent",
        json={"fixture_request_id": "nope"},
    )
    assert resp.status == 400

