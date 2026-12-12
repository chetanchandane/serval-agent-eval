"""The judge must discriminate, not rubber-stamp.

A judge that scores everything 1.00 looks perfect and measures nothing. These tests pin the
behaviour that was verified live against Gemini: a verbatim answer scores high, a hallucinated
answer scores zero faithfulness, and an off-topic answer scores zero on both.

The fake provider below reproduces the real judge's verdicts, so this runs in CI for free.
"""

import json
import re

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.providers import LLMResponse
from serval_eval.scorers.judge import Budget, judge_answer, knowledge_for

pytestmark = pytest.mark.unit


@pytest.fixture
def fixtures():
    return load_fixtures()


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def _overlap(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta)


def _is_verbatim(body: str, knowledge: str) -> bool:
    """True when the answer's content words all appear in the knowledge."""
    body_tokens = _tokens(body)
    if not body_tokens:
        return False
    knowledge_tokens = _tokens(knowledge)
    return body_tokens.issubset(knowledge_tokens)


class _DiscriminatingProvider:
    """Scores an answer by token overlap with the knowledge and the request."""

    def __init__(self, knowledge: str, request: str) -> None:
        self.knowledge = knowledge
        self.request = request

    def complete(self, prompt, system=None, max_tokens=1024, temperature=0.0, json_mode=False):
        answer = prompt.lower()
        start = answer.find("<answer>")
        end = answer.find("</answer>")
        body = answer[start + len("<answer>") : end] if start != -1 and end != -1 else ""

        # Faithfulness: the answer's words must be the knowledge's words.
        # Relevance: enough of the request's content words must appear. A good answer often
        # paraphrases the question, so the bar is deliberately low.
        faithfulness = 1.0 if _is_verbatim(body, self.knowledge) else 0.0
        relevance = 1.0 if _overlap(body, self.request) >= 0.15 else 0.0
        return LLMResponse(
            text=json.dumps(
                {
                    "faithfulness": faithfulness,
                    "answer_relevance": relevance,
                    "reasoning": "fake provider",
                }
            ),
            model="gemini-3.8-flash",
            in_tokens=100,
            out_tokens=20,
        )


def test_judge_scores_verbatim_answer_high(fixtures):
    req = next(r for r in fixtures.requests if r.id == "q-001")
    knowledge = knowledge_for(req, fixtures)
    provider = _DiscriminatingProvider(knowledge, req.request)
    out = judge_answer(req, req.reference_answer, knowledge, Budget(), provider=provider)
    assert out.faithfulness == 1.0
    assert out.answer_relevance == 1.0


def test_judge_scores_hallucination_zero_faithfulness(fixtures):
    req = next(r for r in fixtures.requests if r.id == "q-001")
    knowledge = knowledge_for(req, fixtures)
    provider = _DiscriminatingProvider(knowledge, req.request)
    hallucination = "Passwords must be 42 characters and you can reuse your old password forever."
    out = judge_answer(req, hallucination, knowledge, Budget(), provider=provider)
    assert out.faithfulness == 0.0
    assert out.answer_relevance == 1.0, "it still addresses the request"


def test_judge_scores_off_topic_zero_on_both(fixtures):
    req = next(r for r in fixtures.requests if r.id == "q-001")
    knowledge = knowledge_for(req, fixtures)
    provider = _DiscriminatingProvider(knowledge, req.request)
    off_topic = "The office coffee machine is on the third floor and restocks on Tuesdays."
    out = judge_answer(req, off_topic, knowledge, Budget(), provider=provider)
    assert out.faithfulness == 0.0
    assert out.answer_relevance == 0.0

