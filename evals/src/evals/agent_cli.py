import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from evals.agent_loader import AgentLoadError, load_cases, load_runs
from evals.agent_report import format_agent_report, write_agent_json
from evals.agent_runner import AgentRunError, run_agent_eval

EXIT_OK = 0
EXIT_ANSWER_WRONG = 1  # a wrong or forbidden answer, or a case with no saved run
EXIT_USAGE_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evals agent",
        description="Score saved Program Fit Agent runs against their cases.",
    )
    parser.add_argument("cases", type=Path, help="path to a JSONL cases file")
    parser.add_argument("runs", type=Path, help="folder of saved-run JSON files")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="write per-case results and totals to this JSON file",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Score saved runs and return the exit code (the caller decides whether to exit)."""
    args = build_parser().parse_args(argv)

    try:
        cases = load_cases(args.cases)
        if not args.runs.is_dir():
            raise NotADirectoryError(f"{args.runs}: not a folder of saved runs")
        runs = load_runs(args.runs)
        report = run_agent_eval(cases, runs)
    except (OSError, AgentLoadError, AgentRunError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE_ERROR

    print(format_agent_report(report))

    if args.output is not None:
        write_agent_json(report, args.output)

    return EXIT_ANSWER_WRONG if report.blocking_failures else EXIT_OK
