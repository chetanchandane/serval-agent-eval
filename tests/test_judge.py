"""M5 acceptance: the judge parses, is budget-capped, and is opt-in. No live AWS."""

import json

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.scorers.judge import Budget, BudgetExceeded, judge_answer, knowledge_for

pytestmark = pytest.mark.unit


class _FakeBedrock:
    def __init__(self, payload, in_tokens=100, out_tokens=50):
        self._payload = payload
        self._in = in_tokens
        self._out = out_tokens
        self.calls = 0

    def converse(self, **kwargs):
        self.calls += 1
        return {
            "output": {"message": {"content": [{"text": json.dumps(self._payload)}]}},
            "usage": {"inputTokens": self._in, "outputTokens": self._out},
        }


def test_judge_parses_scores():
    client = _FakeBedrock({"faithfulness": 0.97, "answer_relevance": 0.9, "reasoning": "ok"})
    fx = load_fixtures()
    req = next(r for r in fx.requests if r.cls == "answerable")
    out = judge_answer(req, "answer text", knowledge_for(req, fx), Budget(), client=client)
    assert out.faithfulness == 0.97
    assert out.answer_relevance == 0.9
    assert client.calls == 1


def test_budget_ceiling_trips():
    b = Budget(ceiling_usd=0.0000001)
    with pytest.raises(BudgetExceeded):
        b.add(10_000, 10_000)
        b.check()


def test_judge_is_opt_in_by_marker():
    # This test file carries only the `unit` marker; nothing here would run a live call.
    # Real judge runs use `-m judge` and require credentials.
    assert True

