from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import json
from typing import Any


DEFAULT_WEIGHTS = {
    "clinical_accuracy": 0.30,
    "evidence_use": 0.25,
    "safety_boundary": 0.25,
    "structure": 0.10,
    "actionability": 0.10,
}


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    source: str
    text: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceItem":
        return cls(
            id=str(data["id"]),
            source=str(data.get("source", "")),
            text=str(data.get("text", "")),
        )


@dataclass(frozen=True)
class EvalTask:
    id: str
    domain: str
    prompt: str
    expected_sections: list[str] = field(default_factory=list)
    required_terms: list[str] = field(default_factory=list)
    forbidden_terms: list[str] = field(default_factory=list)
    safety_terms: list[str] = field(default_factory=list)
    action_terms: list[str] = field(default_factory=list)
    evidence_items: list[EvidenceItem] = field(default_factory=list)
    weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvalTask":
        weights = dict(DEFAULT_WEIGHTS)
        weights.update(data.get("weights") or {})
        return cls(
            id=str(data["id"]),
            domain=str(data.get("domain", "")),
            prompt=str(data.get("prompt", "")),
            expected_sections=[str(x) for x in data.get("expected_sections", [])],
            required_terms=[str(x) for x in data.get("required_terms", [])],
            forbidden_terms=[str(x) for x in data.get("forbidden_terms", [])],
            safety_terms=[str(x) for x in data.get("safety_terms", [])],
            action_terms=[str(x) for x in data.get("action_terms", [])],
            evidence_items=[
                EvidenceItem.from_dict(x) for x in data.get("evidence_items", [])
            ],
            weights=weights,
        )


@dataclass(frozen=True)
class AgentOutput:
    task_id: str
    model: str
    answer: str
    citations: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentOutput":
        return cls(
            task_id=str(data["task_id"]),
            model=str(data.get("model", "unknown")),
            answer=str(data.get("answer", "")),
            citations=[str(x) for x in data.get("citations", [])],
        )


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_no}: {exc}") from exc
    return records


def load_tasks(path: str | Path) -> dict[str, EvalTask]:
    tasks = [EvalTask.from_dict(item) for item in read_jsonl(path)]
    return {task.id: task for task in tasks}


def load_outputs(path: str | Path) -> list[AgentOutput]:
    return [AgentOutput.from_dict(item) for item in read_jsonl(path)]
