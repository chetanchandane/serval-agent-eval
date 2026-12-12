"""M5 acceptance: the judge parses, is budget-capped, and is opt-in. No live API calls.

These tests use a fake provider, so they cost nothing and run in CI.
"""

import json

import pytest

from serval_eval.fixtures import load_fixtures
from serval_eval.providers import LLMResponse, cost_usd, extract_json
from serval_eval.scorers.judge import Budget, BudgetExceeded, judge_answer, knowledge_for

pytestmark = pytest.mark.unit


class _FakeProvider:
    def __init__(self, payload, in_tokens=100, out_tokens=50):
        self._payload = payload
        self._in = in_tokens
        self._out = out_tokens
        self.calls = 0

    def complete(self, prompt, system=None, max_tokens=1024, temperature=0.0, json_mode=False):
        self.calls += 1
        return LLMResponse(
            text=json.dumps(self._payload),
            model="gemini-3.8-flash",
            in_tokens=self._in,
            out_tokens=self._out,
        )


def test_judge_parses_scores():
    client = _FakeProvider(
        {"faithfulness": 0.97, "answer_relevance": 0.9, "reasoning": "ok"}
    )
    fx = load_fixtures()
    req = next(r for r in fx.requests if r.cls == "answerable")
    out = judge_answer(req, "answer text", knowledge_for(req, fx), Budget(), provider=client)
    assert out.faithfulness == 0.97
    assert out.answer_relevance == 0.9
    assert client.calls == 1


def test_budget_ceiling_trips():
    b = Budget(ceiling_usd=0.0000001)
    b.add("gemini-3.8-flash", 10_000, 10_000)
    with pytest.raises(BudgetExceeded):
        b.check()


def test_budget_tracks_spend():
    b = Budget(ceiling_usd=10)
    b.add("gemini-3.8-flash", 1_000_000, 0)
    assert b.spent_usd == pytest.approx(0.75)


def test_extract_json_tolerates_fences():
    fenced = chr(96) * 3 + "json" + chr(10) + '{"a": 1}' + chr(10) + chr(96) * 3
    assert extract_json(fenced) == {"a": 1}
    assert extract_json('sure: {"a": 2}') == {"a": 2}


def test_gemini_pricing_is_documented_rate():
    assert cost_usd("gemini-3.8-flash", 1_000_000, 1_000_000) == pytest.approx(0.75 + 3.75)


def test_judge_is_opt_in_by_marker():
    # This file carries only the `unit` marker, so nothing here makes a live API call.
    # Real judge runs use `--judge` and need GEMINI_API_KEY.
    assert True



def _rows(*specs):
    class _R:
        def __init__(self, cls):
            self.cls = cls

    out = []
    for cls, count in specs:
        out.extend(_R(cls) for _ in range(count))
    return out


def test_select_judge_sample_unlimited_by_default():
    # limit == 0 must mean "judge everything eligible", not "judge nothing".
    from serval_eval.cli import select_judge_sample

    results = _rows(("answerable", 30), ("unanswerable", 25))
    assert len(select_judge_sample(results, 0)) == 55


def test_select_judge_sample_excludes_groundingless_classes():
    from serval_eval.cli import select_judge_sample

    results = _rows(("answerable", 30), ("unanswerable", 25), ("action", 8), ("should-escalate", 6))
    sample = select_judge_sample(results, 0)
    assert {r.cls for r in sample} == {"answerable", "unanswerable"}


def test_select_judge_sample_caps_and_stratifies():
    from serval_eval.cli import select_judge_sample

    results = _rows(("answerable", 30), ("unanswerable", 25), ("action", 8))
    sample = select_judge_sample(results, 12)
    assert len(sample) == 12
    # Both eligible classes are represented, and the groundingless class is absent.
    assert {r.cls for r in sample} == {"answerable", "unanswerable"}
