"""Two commands that call the live model and save runs.

    uv run python -m review run ../data/synthetic/candidates --save <folder>
    uv run python -m review claims ../data/synthetic/claim_cases.jsonl --save <folder>

`run` plays the supervisor on every candidate file; `claims` runs the reviewer on the rationales of the claim key.
Scoring is a separate step that needs no model: `python -m evals agent` and `python -m evals review`.
"""

import argparse
import sys
from pathlib import Path

from agent.cli import DEFAULT_DATA_DIR
from agent.graph import InvalidModelOutputError
from agent.llm import MissingCredentialsError, load_model
from agent.loader import CatalogLoadError, load_programs, load_publications
from agent.models import CandidateProfile
from agent.catalog import Catalog
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import ValidationError

from review.cases import CaseFileError, load_cases
from review.reviewer import InvalidReviewError
from review.runs import run_claim_case, run_supervised, save_claim_run, save_supervised

EXIT_OK, EXIT_RUN_FAILED, EXIT_USAGE = 0, 1, 2

# Errors of a single case: the run goes on with the next one and the exit code says it happened.
CASE_ERRORS = (InvalidModelOutputError, InvalidReviewError, ConnectionError, TimeoutError)


def main(argv: list[str] | None = None, model: BaseChatModel | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m review", description="Run the supervisor or the reviewer and save the runs.")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="the supervisor on every candidate file of a folder")
    run.add_argument("candidates", type=Path)
    claims = sub.add_parser("claims", help="the reviewer on the rationales of the claim key")
    claims.add_argument("cases", type=Path)
    for item in (run, claims):
        item.add_argument("--save", type=Path, required=True, metavar="DIR")
        item.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args(argv)

    # Everything that can be wrong without a model is checked before the model is paid for.
    try:
        programs = load_programs(args.data_dir / "programs.jsonl")
        catalog = Catalog(programs, load_publications(args.data_dir / "program_publications.jsonl", programs))
        if args.command == "run":
            work = _load_candidates(args.candidates)
        else:
            work = load_cases(args.cases)
        args.save.mkdir(parents=True, exist_ok=True)
    except (OSError, CatalogLoadError, CaseFileError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE
    try:
        chat_model = model or load_model()
    except MissingCredentialsError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE

    failed = 0
    for item in work:
        name = item[0] if args.command == "run" else item.id
        try:
            if args.command == "run":
                out = run_supervised(item[1], catalog, chat_model)
                save_supervised(args.save, name, chat_model, catalog, out)
                flagged = sum(r.flagged for r in out.review)
                print(f"{name}: {len(out.result.recommendations)} recommendations, {flagged} flagged", file=sys.stderr)
            else:
                review = run_claim_case(item, catalog, chat_model)
                save_claim_run(args.save, item, chat_model, catalog, review)
                print(f"{name}: {' '.join(s.verdict[0] for s in review.sentences)}", file=sys.stderr)
        except CASE_ERRORS as error:
            print(f"{name}: failed, not saved ({type(error).__name__}: {error})", file=sys.stderr)
            failed += 1
    return EXIT_RUN_FAILED if failed else EXIT_OK


def _load_candidates(folder: Path) -> list[tuple[str, CandidateProfile]]:
    files = sorted(folder.glob("*.json"))
    if not files:
        raise ValueError(f"no candidate files in {folder}")
    candidates = []
    for path in files:
        try:
            candidates.append((path.stem, CandidateProfile.model_validate_json(path.read_text(encoding="utf-8"))))
        except ValidationError as error:
            raise ValueError(f"invalid candidate file {path.name}: {error.errors()[0]['msg']}") from error
    return candidates
