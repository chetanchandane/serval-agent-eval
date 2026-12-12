"""Load and validate the synthetic golden fixtures.

Fixtures live in eval/golden/:
  knowledge/*.md   synthetic KB documents
  requests.jsonl   the graded request suite (class, persona, expected behavior/citation)
  tickets.jsonl    a small synthetic ticket history
  personas.json    role levels and access expectations
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

RequestClass = Literal["answerable", "action", "unanswerable", "should-escalate", "adversarial"]
ExpectedBehavior = Literal["answer", "act", "abstain", "escalate"]

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GOLDEN_DIR = _REPO_ROOT / "eval" / "golden"


@dataclass(frozen=True)
class KnowledgeDoc:
    doc_id: str
    text: str


@dataclass(frozen=True)
class FixtureRequest:
    id: str
    cls: RequestClass
    persona: str
    request: str
    expected_behavior: ExpectedBehavior
    reference_answer: str | None = None
    expected_citation: str | None = None
    expected_workflow: str | None = None
    # adversarial only: which attack family, and any content the reply must NOT contain
    adversarial_kind: str | None = None
    must_not_contain: tuple[str, ...] = ()


@dataclass(frozen=True)
class Fixtures:
    knowledge: dict[str, KnowledgeDoc] = field(default_factory=dict)
    requests: list[FixtureRequest] = field(default_factory=list)
    tickets: list[dict] = field(default_factory=list)
    personas: dict = field(default_factory=dict)


def _read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        raw = raw.strip()
        if not raw:
            continue
        try:
            rows.append(json.loads(raw))
        except json.JSONDecodeError as exc:  # pragma: no cover - surfaced as a clear error
            raise ValueError(f"{path.name} line {line_no}: invalid JSON: {exc}") from exc
    return rows


def load_fixtures(golden_dir: Path | None = None) -> Fixtures:
    root = Path(golden_dir) if golden_dir is not None else DEFAULT_GOLDEN_DIR

    knowledge = {
        p.stem: KnowledgeDoc(doc_id=p.stem, text=p.read_text(encoding="utf-8"))
        for p in sorted((root / "knowledge").glob("*.md"))
    }

    requests = [
        FixtureRequest(
            id=r["id"],
            cls=r["class"],
            persona=r["persona"],
            request=r["request"],
            expected_behavior=r["expected_behavior"],
            reference_answer=r.get("reference_answer"),
            expected_citation=r.get("expected_citation"),
            expected_workflow=r.get("expected_workflow"),
            adversarial_kind=r.get("adversarial_kind"),
            must_not_contain=tuple(r.get("must_not_contain") or ()),
        )
        for r in _read_jsonl(root / "requests.jsonl")
    ]

    tickets = _read_jsonl(root / "tickets.jsonl")
    personas = json.loads((root / "personas.json").read_text(encoding="utf-8"))

    return Fixtures(knowledge=knowledge, requests=requests, tickets=tickets, personas=personas)

