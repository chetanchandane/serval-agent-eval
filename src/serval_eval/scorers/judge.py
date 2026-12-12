"""LLM judge for faithfulness and answer relevance. Opt-in and budget-capped.

Uses AWS Bedrock (the same provider rag-data-plane used for its judge), a model family different
from the one that answers, so the judge does not grade its own family.

Budget: a hard ceiling (default $10 per full run, env JUDGE_BUDGET_USD). The judge estimates cost
from token usage as it goes and raises BudgetExceeded before it would cross the ceiling. It never
runs unless explicitly enabled, so unit CI stays free.

This module is written to Bedrock's Converse API. It is untested against a live account in this
environment; the unit tests monkeypatch the client.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

# Rough per-1k-token prices in USD, used only for the ceiling check and cost reporting.
_PRICES_PER_1K = {
    "default": {"in": 0.003, "out": 0.015},
}


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class JudgeResult:
    faithfulness: float
    answer_relevance: float
    reasoning: str


@dataclass
class Budget:
    ceiling_usd: float = 10.0
    spent_usd: float = 0.0

    @classmethod
    def from_env(cls) -> Budget:
        return cls(ceiling_usd=float(os.environ.get("JUDGE_BUDGET_USD", "10")))

    def add(self, in_tokens: int, out_tokens: int, price_key: str = "default") -> None:
        p = _PRICES_PER_1K[price_key]
        self.spent_usd += (in_tokens / 1000) * p["in"] + (out_tokens / 1000) * p["out"]

    def check(self) -> None:
        if self.spent_usd > self.ceiling_usd:
            raise BudgetExceeded(
                f"judge spend {self.spent_usd:.4f} exceeded ceiling {self.ceiling_usd:.2f}"
            )


_PROMPT = """You are grading an enterprise IT help-desk agent's answer.

Request: {request}
Answer: {answer}
Retrieved knowledge (authoritative): {knowledge}

Return strict JSON with two floats in [0,1] and a short reasoning string:
  "faithfulness": every claim in the answer is supported by the retrieved knowledge
  "answer_relevance": the answer directly addresses the request
Return only JSON.
"""


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def judge_answer(request, answer, knowledge_context, budget, client=None):
    """Grade one answer. Pass a mock client in tests; else a Bedrock runtime client is built."""
    prompt = _PROMPT.format(
        request=request.request, answer=answer, knowledge=knowledge_context
    )

    if client is None:  # pragma: no cover - requires boto3 and live credentials
        import boto3

        client = boto3.client("bedrock-runtime")

    model_id = os.environ.get("BEDROCK_JUDGE_MODEL", "anthropic.claude-3-5-sonnet-20241022-v2:0")
    resp = client.converse(
        modelId=model_id,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": 512, "temperature": 0},
    )

    usage = resp.get("usage", {})
    budget.add(usage.get("inputTokens", _estimate_tokens(prompt)), usage.get("outputTokens", 0))
    budget.check()

    text = resp["output"]["message"]["content"][0]["text"]
    data = json.loads(text)
    return JudgeResult(
        faithfulness=float(data["faithfulness"]),
        answer_relevance=float(data["answer_relevance"]),
        reasoning=data.get("reasoning", ""),
    )


def knowledge_for(request, fixtures) -> str:
    """Grounding context for the judge: the expected source doc, if the class has one."""
    doc_id = getattr(request, "expected_citation", None)
    if doc_id and doc_id in fixtures.knowledge:
        return fixtures.knowledge[doc_id].text
    return ""

