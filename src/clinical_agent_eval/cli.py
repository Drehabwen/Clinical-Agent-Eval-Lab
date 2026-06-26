from __future__ import annotations

import argparse

from .report import render_markdown_report, write_report
from .schemas import load_outputs, load_tasks
from .scorer import score_outputs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clinical-agent-eval",
        description="Evaluate clinical agent outputs against task rubrics.",
    )
    parser.add_argument("--tasks", required=True, help="Path to task JSONL file.")
    parser.add_argument("--outputs", required=True, help="Path to output JSONL file.")
    parser.add_argument("--out", required=True, help="Path to Markdown report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    tasks = load_tasks(args.tasks)
    outputs = load_outputs(args.outputs)
    results = score_outputs(tasks, outputs)
    report = render_markdown_report(tasks, results)
    path = write_report(args.out, report)
    print(f"Wrote report: {path}")
    print(f"Scored outputs: {len(results)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
