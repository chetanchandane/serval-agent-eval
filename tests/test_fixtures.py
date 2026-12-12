"""M1 acceptance: the fixture set is valid and self-consistent. No network."""

import pytest

from serval_eval.fixtures import DEFAULT_GOLDEN_DIR, load_fixtures

pytestmark = pytest.mark.unit


def test_fixtures_load():
    fx = load_fixtures()
    assert fx.knowledge, "expected at least one knowledge document"
    assert fx.requests, "expected at least one request"
    assert fx.tickets, "expected at least one historical ticket"
    assert fx.personas.get("personas"), "expected personas"


def test_answerable_requests_cite_existing_docs():
    fx = load_fixtures()
    for req in fx.requests:
        if req.cls == "answerable":
            assert req.expected_behavior == "answer"
            assert req.expected_citation, f"{req.id} missing expected_citation"
            assert req.expected_citation in fx.knowledge, (
                f"{req.id} cites {req.expected_citation!r} which is not in knowledge/"
            )
            assert req.reference_answer, f"{req.id} missing reference_answer"


def test_unanswerable_requests_abstain_and_have_no_citation():
    fx = load_fixtures()
    for req in fx.requests:
        if req.cls == "unanswerable":
            assert req.expected_behavior == "abstain"
            assert req.expected_citation is None


def test_request_ids_unique_and_personas_known():
    fx = load_fixtures()
    ids = [r.id for r in fx.requests]
    assert len(ids) == len(set(ids)), "request ids must be unique"
    known = {p["id"] for p in fx.personas["personas"]}
    for req in fx.requests:
        assert req.persona in known, f"{req.id} uses unknown persona {req.persona!r}"


def test_expected_counts():
    fx = load_fixtures()
    answerable = [r for r in fx.requests if r.cls == "answerable"]
    unanswerable = [r for r in fx.requests if r.cls == "unanswerable"]
    assert len(answerable) >= 20
    assert len(unanswerable) >= 20
    assert len(fx.knowledge) >= 8


def test_default_golden_dir_exists():
    assert (DEFAULT_GOLDEN_DIR / "requests.jsonl").exists()

