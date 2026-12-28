import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from evals.claim_review import ClaimLoadError, format_report, load_key, score_runs

EXIT_OK = 0
EXIT_REVIEW_WRONG = 1  # a must-flag sentence was not flagged, or a case has no saved run
EXIT_USAGE_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="evals review", description="Score saved reviewer runs against the claim key.")
    parser.add_argument("claim_cases", type=Path, help="path to claim_cases.jsonl")
    parser.add_argument("runs", type=Path, nargs="+", help="one or more folders of saved reviewer runs (one folder per run)")
    parser.add_argument("--output", type=Path, default=None, help="write the scores to this JSON file")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = score_runs(load_key(args.claim_cases), args.runs)
    except (OSError, ClaimLoadError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE_ERROR
    print(format_report(report))
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return EXIT_REVIEW_WRONG if report.blocking_failures else EXIT_OK
