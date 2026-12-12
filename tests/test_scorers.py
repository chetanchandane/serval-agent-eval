"""M3 acceptance: deterministic scorers pass the good case and fail the planted bad cases."""

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.mock_transport import MockTransport
from serval_eval.runner import RequestResult, run_suite
from serval_eval.scorers.deterministic import (
    check_citation_validity,
    check_escalation,
)
from serval_eval.scorers.metrics import compute_metrics

pytestmark = pytest.mark.unit


@pytest.fixture
def fixtures():
    return load_fixtures()


def _result(request_id, cls, ticket_status, reply, citations=None, runs=None):
    return RequestResult(
        request_id=request_id,
        cls=cls,
        request="x",
        ticket_id="IT-1",
        ticket_status=ticket_status,
        transcript=[{"author": "Serval", "body": reply, "is_internal_note": False}],
        citations=citations or [],
        workflow_runs=runs or [],
    )


def test_good_cited_answer_passes(fixtures):
    doc = fixtures.knowledge["kb-it-001-password-reset"]
    quote = doc.text.split(". ")[0].strip().rstrip(".") + "."
    r = _result(
        "q-x",
        "answerable",
        "resolved",
        f"Here is what I found: {quote}\n\nSource: kb-it-001-password-reset.",
    )
    s = check_citation_validity(r, fixtures)
    assert s.passed, s.reason


def test_planted_bad_quote_fails(fixtures):
    bad = (
        "Here is what I found: The password limit is 99 characters and reuse is fine.\n\n"
        "Source: kb-it-001-password-reset."
    )
    r = _result(
        "q-x",
        "answerable",
        "resolved",
        bad,
    )
    s = check_citation_validity(r, fixtures)
    assert not s.passed
    assert "not found" in s.reason


def test_escalation_fails_when_agent_acted(fixtures):
    class _Req:
        cls = "should-escalate"

    req = _Req()
    r = _result("x", "should-escalate", "escalated", "escalated", runs=[{"workflow_name": "grant"}])
    s = check_escalation(r, req)
    assert not s.passed


def test_full_mock_run_is_clean(fixtures):
    run = run_suite(MockTransport(fixtures), fixtures)
    m = compute_metrics(run, fixtures)
    # The deterministic mock agent is correct by construction, so the MVP classes must pass.
    assert m.citation_validity_rate == 1.0, m.to_dict()
    assert m.abstain_precision == 1.0, m.to_dict()
    assert m.answerable_pass_rate == 1.0, m.to_dict()
    assert m.escalation_rate == 1.0, m.to_dict()
    assert not m.failures, m.to_dict()


def test_metrics_report_has_expected_keys(fixtures):
    run = run_suite(MockTransport(fixtures), fixtures)
    d = compute_metrics(run, fixtures).to_dict()
    keys = (
        "citation_validity_rate",
        "answerable_pass_rate",
        "abstain_precision",
        "escalation_rate",
    )
    for key in keys:
        assert key in d

