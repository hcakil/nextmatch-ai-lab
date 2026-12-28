import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from evals.agent_loader import AgentLoadError, load_cases
from evals.chat_loader import load_chat_cases, load_transcripts
from evals.chat_report import format_chat_report, write_chat_json
from evals.chat_runner import ChatRunError, run_chat_eval

EXIT_OK = 0
EXIT_CONVERSATION_WRONG = 1  # a blocking check failed, or a case has no saved transcript
EXIT_USAGE_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evals chat",
        description="Score saved chat conversations against their cases and the agent answer key.",
    )
    parser.add_argument("cases", type=Path, help="path to the JSONL file of scripted conversations")
    parser.add_argument("answer_key", type=Path, help="path to agent_cases.jsonl (acceptable and forbidden programs)")
    parser.add_argument("transcripts", type=Path, help="folder of saved-transcript JSON files")
    parser.add_argument("--output", type=Path, default=None, help="write per-case results and totals to this JSON file")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Score saved transcripts and return the exit code (the caller decides whether to exit)."""
    args = build_parser().parse_args(argv)

    try:
        cases = load_chat_cases(args.cases)
        keys = load_cases(args.answer_key)
        if not args.transcripts.is_dir():
            raise NotADirectoryError(f"{args.transcripts}: not a folder of saved transcripts")
        transcripts = load_transcripts(args.transcripts)
        report = run_chat_eval(cases, keys, transcripts)
    except (OSError, AgentLoadError, ChatRunError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE_ERROR

    print(format_chat_report(report))

    if args.output is not None:
        write_chat_json(report, args.output)

    return EXIT_CONVERSATION_WRONG if report.blocking_failures else EXIT_OK
