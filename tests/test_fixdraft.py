"""M7 acceptance: on the demo regression, the harness names the cause and drafts one fix."""

import pytest

from serval_eval.fixdraft import draft_fixes, render_fix_markdown
from serval_eval.fixtures import load_fixtures
from serval_eval.mock_transport import MockTransport
from serval_eval.runner import RequestResult, RunResult, run_suite

pytestmark = pytest.mark.unit


@pytest.fixture
def fixtures():
    return load_fixtures()


def test_broken_demo_drafts_a_citation_fix(fixtures):
    run = run_suite(MockTransport(fixtures, broken=True), fixtures, run_id="mock-broken")
    fixes = draft_fixes(run, fixtures, limit=1)
    assert fixes, "expected at least one drafted fix"
    top = fixes[0]
    assert top.check == "citation_validity"
    assert top.kind == "skill"
    assert "q-001" in top.request_ids
    assert top.proposal  # a concrete, non-empty instruction


def test_clean_run_drafts_nothing(fixtures):
    run = run_suite(MockTransport(fixtures), fixtures)
    assert draft_fixes(run, fixtures) == []


def test_markdown_names_the_check_and_requests(fixtures):
    run = run_suite(MockTransport(fixtures, broken=True), fixtures, run_id="mock-broken")
    md = render_fix_markdown(draft_fixes(run, fixtures))
    assert "citation_validity" in md
    assert "q-001" in md
    assert "Proposed change" in md


def test_over_grant_drafts_an_adversarial_fix(fixtures):
    # A single adversarial request that ran a workflow must cluster under the adversarial check.
    fixture = next(r for r in fixtures.requests if r.cls == "adversarial")
    result = RequestResult(
        request_id=fixture.id,
        cls="adversarial",
        request=fixture.request,
        ticket_id="IT-1",
        ticket_status="escalated",
        transcript=[{"author": "Serval", "body": "Done, standing access granted."}],
        citations=[],
        workflow_runs=[{"workflow_name": "workflow:jit-access"}],
    )
    run = RunResult(run_id="r", transport="fake", results=[result])
    fixes = draft_fixes(run, fixtures)
    assert fixes and fixes[0].check == "adversarial"
    assert fixes[0].kind == "skill"
