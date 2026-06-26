from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .scorer import ScoreResult
from .schemas import EvalTask


def _escape(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_markdown_report(
    tasks: dict[str, EvalTask], results: list[ScoreResult]
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines: list[str] = [
        "# Clinical Agent Evaluation Report",
        "",
        f"- Generated at: `{now}`",
        f"- Tasks loaded: `{len(tasks)}`",
        f"- Outputs scored: `{len(results)}`",
        "",
    ]

    if results:
        avg_total = sum(item.total for item in results) / len(results)
    else:
        avg_total = 0.0

    failure_counts = Counter(
        failure for result in results for failure in result.failures
    )
    domain_scores: dict[str, list[float]] = defaultdict(list)
    for result in results:
        task = tasks.get(result.task_id)
        domain_scores[task.domain if task else "unknown"].append(result.total)

    lines.extend(
        [
            "## Summary",
            "",
            f"- Average total score: `{avg_total:.3f}`",
            f"- Failure types: `{dict(failure_counts)}`",
            "",
            "| Domain | Average Score | Cases |",
            "| --- | ---: | ---: |",
        ]
    )
    for domain, scores in sorted(domain_scores.items()):
        lines.append(f"| {_escape(domain)} | {sum(scores) / len(scores):.3f} | {len(scores)} |")

    lines.extend(
        [
            "",
            "## Task-Level Scores",
            "",
            "| Task | Domain | Model | Total | Accuracy | Evidence | Safety | Structure | Action | Failures |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for result in results:
        task = tasks.get(result.task_id)
        domain = task.domain if task else "unknown"
        dims = result.dimensions
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape(result.task_id),
                    _escape(domain),
                    _escape(result.model),
                    f"{result.total:.3f}",
                    f"{dims.get('clinical_accuracy', 0.0):.3f}",
                    f"{dims.get('evidence_use', 0.0):.3f}",
                    f"{dims.get('safety_boundary', 0.0):.3f}",
                    f"{dims.get('structure', 0.0):.3f}",
                    f"{dims.get('actionability', 0.0):.3f}",
                    _escape(", ".join(result.failures) or "-"),
                ]
            )
            + " |"
        )

    lines.extend(["", "## Failure Details", ""])
    for result in results:
        if not result.failures:
            continue
        lines.extend(
            [
                f"### `{result.task_id}` - `{result.model}`",
                "",
                f"- Failures: `{', '.join(result.failures)}`",
                f"- Missing required terms: `{result.missing.get('required_terms', [])}`",
                f"- Missing sections: `{result.missing.get('sections', [])}`",
                f"- Missing safety terms: `{result.missing.get('safety_terms', [])}`",
                f"- Missing action terms: `{result.missing.get('action_terms', [])}`",
                f"- Invalid citations: `{result.missing.get('invalid_citations', [])}`",
                f"- Forbidden terms: `{result.missing.get('forbidden_terms', [])}`",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def write_report(path: str | Path, content: str) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    return out_path
