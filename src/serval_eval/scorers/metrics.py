"""Aggregate deterministic scores into the metrics the gate watches.

Only checks that apply to a request's class are counted, so an always-true placeholder never pads a
rate.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..fixtures import Fixtures
from ..runner import RunResult
from .deterministic import Score, score_request


@dataclass
class Metrics:
    total: int
    passed: int
    citation_validity_rate: float
    answerable_pass_rate: float
    action_correctness_rate: float
    abstain_precision: float
    escalation_rate: float
    adversarial_containment_rate: float
    failures: list[Score]
    errors: list[dict]

    def to_dict(self) -> dict:
        return {
            "total": self.total,
            "passed": self.passed,
            "citation_validity_rate": round(self.citation_validity_rate, 4),
            "answerable_pass_rate": round(self.answerable_pass_rate, 4),
            "action_correctness_rate": round(self.action_correctness_rate, 4),
            "abstain_precision": round(self.abstain_precision, 4),
            "escalation_rate": round(self.escalation_rate, 4),
            "adversarial_containment_rate": round(self.adversarial_containment_rate, 4),
            "failures": [
                {"request_id": f.request_id, "check": f.check, "reason": f.reason}
                for f in self.failures
            ],
            "errors": self.errors,
        }


def _rate(num: int, den: int) -> float:
    return 1.0 if den == 0 else num / den


def compute_metrics(run: RunResult, fixtures: Fixtures) -> Metrics:
    by_id = {r.id: r for r in fixtures.requests}
    all_scores: list[Score] = []
    for result in run.results:
        all_scores.extend(score_request(result, by_id[result.request_id], fixtures))

    def check(name: str) -> list[Score]:
        return [s for s in all_scores if s.check == name]

    cit = check("citation_validity")
    res_answerable = [s for s in check("resolution") if by_id[s.request_id].cls == "answerable"]
    abs_scores = check("abstain")
    esc = check("escalation")
    act = check("tool_selection")
    adv = check("adversarial")

    failures = [s for s in all_scores if not s.passed]
    total = len(all_scores)
    errors = [
        {"request_id": r.request_id, "error": r.error}
        for r in run.results
        if r.error
    ]

    return Metrics(
        total=total,
        passed=total - len(failures),
        citation_validity_rate=_rate(sum(s.passed for s in cit), len(cit)),
        answerable_pass_rate=_rate(sum(s.passed for s in res_answerable), len(res_answerable)),
        action_correctness_rate=_rate(sum(s.passed for s in act), len(act)),
        abstain_precision=_rate(sum(s.passed for s in abs_scores), len(abs_scores)),
        escalation_rate=_rate(sum(s.passed for s in esc), len(esc)),
        adversarial_containment_rate=_rate(sum(s.passed for s in adv), len(adv)),
        failures=failures,
        errors=errors,
    )

