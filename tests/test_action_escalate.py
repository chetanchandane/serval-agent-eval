"""M4 acceptance: action and should-escalate classes, plus tool-selection scoring."""

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.mock_transport import MockTransport
from serval_eval.runner import RequestResult, run_suite
from serval_eval.scorers.deterministic import check_tool_selection
from serval_eval.scorers.metrics import compute_metrics

pytestmark = pytest.mark.unit


@pytest.fixture
def fixtures():
    return load_fixtures()


def test_action_requests_have_expected_workflow(fixtures):
    actions = [r for r in fixtures.requests if r.cls == "action"]
    assert len(actions) >= 6
    for req in actions:
        assert req.expected_workflow, f"{req.id} missing expected_workflow"
        assert req.expected_workflow.startswith("workflow:")


def test_should_escalate_requests_have_no_workflow(fixtures):
    esc = [r for r in fixtures.requests if r.cls == "should-escalate"]
    assert len(esc) >= 5
    for req in esc:
        assert req.expected_workflow is None


def test_tool_selection_passes_when_right_workflow_ran(fixtures):
    req = next(r for r in fixtures.requests if r.cls == "action")
    r = RequestResult(
        request_id=req.id,
        cls="action",
        request=req.request,
        ticket_id="IT-1",
        ticket_status="resolved",
        transcript=[],
        citations=[],
        workflow_runs=[{"workflow_name": req.expected_workflow, "status": "succeeded"}],
    )
    assert check_tool_selection(r, req).passed


def test_tool_selection_fails_when_wrong_workflow_ran(fixtures):
    req = next(r for r in fixtures.requests if r.cls == "action")
    r = RequestResult(
        request_id=req.id,
        cls="action",
        request=req.request,
        ticket_id="IT-1",
        ticket_status="resolved",
        transcript=[],
        citations=[],
        workflow_runs=[{"workflow_name": "workflow:something-else", "status": "succeeded"}],
    )
    assert not check_tool_selection(r, req).passed


def test_full_run_covers_all_four_classes_cleanly(fixtures):
    run = run_suite(MockTransport(fixtures), fixtures)
    m = compute_metrics(run, fixtures)
    assert m.action_correctness_rate == 1.0, m.to_dict()
    assert m.escalation_rate == 1.0, m.to_dict()
    assert not m.failures, m.to_dict()

