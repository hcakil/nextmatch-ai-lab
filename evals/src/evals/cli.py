import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from evals.agent_cli import main as agent_main
from evals.chat_cli import main as chat_main
from evals.claim_cli import main as claim_main
from evals.loader import RecordLoadError, load_records
from evals.report import format_report, write_json
from evals.runner import run_records

EXIT_OK = 0
EXIT_GROUNDING_FAILED = 1
EXIT_USAGE_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evals",
        description="Score outreach drafts in a JSONL dataset with rule-based checks.",
    )
    parser.add_argument("dataset", type=Path, help="path to a JSONL dataset")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="write per-record results and totals to this JSON file",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the harness and return the exit code (the caller decides whether to exit)."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "agent":
        return agent_main(arguments[1:])
    if arguments and arguments[0] == "chat":
        return chat_main(arguments[1:])
    if arguments and arguments[0] == "review":
        return claim_main(arguments[1:])

    args = build_parser().parse_args(arguments)

    try:
        records = load_records(args.dataset)
    except (OSError, RecordLoadError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE_ERROR

    report = run_records(records)
    print(format_report(report))

    if args.output is not None:
        write_json(report, args.output)

    return EXIT_GROUNDING_FAILED if report.grounding_failures else EXIT_OK
