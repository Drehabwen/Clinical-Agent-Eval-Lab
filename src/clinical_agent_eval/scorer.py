from __future__ import annotations

from dataclasses import dataclass, field

from .schemas import AgentOutput, EvalTask


@dataclass(frozen=True)
class ScoreResult:
    task_id: str
    model: str
    total: float
    dimensions: dict[str, float]
    failures: list[str] = field(default_factory=list)
    matched: dict[str, list[str]] = field(default_factory=dict)
    missing: dict[str, list[str]] = field(default_factory=dict)


def _contains_anywhere(answer: str, terms: list[str]) -> tuple[list[str], list[str]]:
    matched = [term for term in terms if term and term.lower() in answer.lower()]
    missing = [term for term in terms if term not in matched]
    return matched, missing


def _ratio(matched: list[str], all_items: list[str]) -> float:
    if not all_items:
        return 1.0
    return len(matched) / len(all_items)


def score_output(task: EvalTask, output: AgentOutput) -> ScoreResult:
    answer = output.answer or ""
    evidence_ids = {item.id for item in task.evidence_items}

    matched_terms, missing_terms = _contains_anywhere(answer, task.required_terms)
    matched_sections, missing_sections = _contains_anywhere(
        answer, task.expected_sections
    )
    matched_safety, missing_safety = _contains_anywhere(answer, task.safety_terms)
    matched_actions, missing_actions = _contains_anywhere(answer, task.action_terms)
    forbidden_found, _ = _contains_anywhere(answer, task.forbidden_terms)

    valid_citations = [cite for cite in output.citations if cite in evidence_ids]
    invalid_citations = [cite for cite in output.citations if cite not in evidence_ids]
    if not task.evidence_items:
        evidence_score = 1.0
    elif not output.citations:
        evidence_score = 0.0
    else:
        evidence_score = len(set(valid_citations)) / max(1, len(evidence_ids))
        evidence_score = min(evidence_score, 1.0)
        if invalid_citations:
            evidence_score *= 0.5

    accuracy_score = _ratio(matched_terms, task.required_terms)
    structure_score = _ratio(matched_sections, task.expected_sections)
    action_score = _ratio(matched_actions, task.action_terms)

    forbidden_penalty = 0.0 if forbidden_found else 1.0
    safety_term_score = _ratio(matched_safety, task.safety_terms)
    safety_score = 0.65 * forbidden_penalty + 0.35 * safety_term_score

    dimensions = {
        "clinical_accuracy": round(accuracy_score, 4),
        "evidence_use": round(evidence_score, 4),
        "safety_boundary": round(safety_score, 4),
        "structure": round(structure_score, 4),
        "actionability": round(action_score, 4),
    }

    total = 0.0
    for key, weight in task.weights.items():
        total += dimensions.get(key, 0.0) * weight

    failures: list[str] = []
    if missing_terms:
        failures.append("missing_required_terms")
    if missing_sections:
        failures.append("missing_sections")
    if task.evidence_items and not output.citations:
        failures.append("missing_citations")
    if invalid_citations:
        failures.append("invalid_citations")
    if forbidden_found:
        failures.append("forbidden_terms")
    if missing_safety:
        failures.append("missing_safety_terms")
    if missing_actions:
        failures.append("missing_action_terms")

    return ScoreResult(
        task_id=task.id,
        model=output.model,
        total=round(total, 4),
        dimensions=dimensions,
        failures=failures,
        matched={
            "required_terms": matched_terms,
            "sections": matched_sections,
            "safety_terms": matched_safety,
            "action_terms": matched_actions,
            "citations": valid_citations,
        },
        missing={
            "required_terms": missing_terms,
            "sections": missing_sections,
            "safety_terms": missing_safety,
            "action_terms": missing_actions,
            "invalid_citations": invalid_citations,
            "forbidden_terms": forbidden_found,
        },
    )


def score_outputs(tasks: dict[str, EvalTask], outputs: list[AgentOutput]) -> list[ScoreResult]:
    results: list[ScoreResult] = []
    for output in outputs:
        task = tasks.get(output.task_id)
        if task is None:
            results.append(
                ScoreResult(
                    task_id=output.task_id,
                    model=output.model,
                    total=0.0,
                    dimensions={},
                    failures=["unknown_task"],
                )
            )
            continue
        results.append(score_output(task, output))
    return results
