import argparse
import json
import sys
from pathlib import Path

from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import ValidationError

from agent.catalog import Catalog
from agent.graph import InvalidModelOutputError, run_agent
from agent.llm import MissingCredentialsError, load_model
from agent.loader import CatalogLoadError, load_programs, load_publications
from agent.models import CandidateProfile, RecommendationResult
from agent import tracing
from agent.saving import prompt_version, save_run

# agent/src/agent/cli.py -> the repository root is three folders up
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "synthetic"

EXIT_OK = 0
EXIT_INVALID_MODEL_OUTPUT = 1
EXIT_USAGE = 2


def format_result(result: RecommendationResult) -> str:
    lines = []
    if result.recommendations:
        for item in result.recommendations:
            lines.append(f"{item.rank}. {item.program_id}")
            lines.append(f"   Why: {item.rationale}")
            lines.append(f"   Sources: {', '.join(item.source_ids)}")
    else:
        lines.append(f"No recommendations. {result.reason}")

    if result.rejected:
        lines.append("")
        lines.append("Rejected by validation:")
        for item in result.rejected:
            lines.append(f"- {item.program_id}: {item.reason}")

    lines.append("")
    lines.append("Tool calls:")
    if result.tool_calls:
        for call in result.tool_calls:
            lines.append(f"- {call.name}({json.dumps(call.args)})")
    else:
        lines.append("- none (the model answered without searching)")
    return "\n".join(lines)


def main(argv: list[str] | None = None, model: BaseChatModel | None = None) -> int:
    """Run the agent on one candidate file. `model` lets tests pass a scripted model."""
    parser = argparse.ArgumentParser(
        prog="python -m agent",
        description="Rank synthetic residency programs for a synthetic candidate.",
    )
    parser.add_argument("candidate", type=Path, help="path to a candidate JSON file")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="folder with programs.jsonl and program_publications.jsonl",
    )
    parser.add_argument("--json", action="store_true", help="print the full result as JSON")
    parser.add_argument(
        "--save",
        type=Path,
        default=None,
        metavar="DIR",
        help="also save the run as DIR/<candidate file name>.json (model, prompt version, result)",
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="send the run to Langfuse as a trace (needs LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)",
    )
    args = parser.parse_args(argv)

    # Everything that can be wrong with the inputs is checked before any model call.
    try:
        candidate = CandidateProfile.model_validate_json(args.candidate.read_text(encoding="utf-8"))
    except OSError as error:
        print(f"Cannot read the candidate file: {error}", file=sys.stderr)
        return EXIT_USAGE
    except ValidationError as error:
        fields = "; ".join(
            f"field '{'.'.join(str(p) for p in item['loc'])}': {item['msg']}"
            for item in error.errors()
        )
        print(f"Invalid candidate file {args.candidate.name}: {fields}", file=sys.stderr)
        return EXIT_USAGE

    try:
        programs = load_programs(args.data_dir / "programs.jsonl")
        publications = load_publications(args.data_dir / "program_publications.jsonl", programs)
    except (OSError, CatalogLoadError) as error:
        print(f"Cannot load the catalog: {error}", file=sys.stderr)
        return EXIT_USAGE

    # Make the save folder now, so a bad path fails before the model is paid for.
    if args.save is not None:
        try:
            args.save.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            print(f"Cannot create the save folder: {error}", file=sys.stderr)
            return EXIT_USAGE

    if args.trace:
        try:
            tracing.check_credentials()
        except tracing.MissingTracingCredentialsError as error:
            print(str(error), file=sys.stderr)
            return EXIT_USAGE

    try:
        chat_model = model or load_model()
    except MissingCredentialsError as error:
        print(str(error), file=sys.stderr)
        return EXIT_USAGE

    catalog = Catalog(programs, publications)
    config = None
    if args.trace:
        config = tracing.trace_config(
            tracing.create_handler(), args.candidate.stem, prompt_version(catalog)
        )
    try:
        result = run_agent(candidate, catalog, chat_model, config)
    except InvalidModelOutputError as error:
        print(str(error), file=sys.stderr)
        return EXIT_INVALID_MODEL_OUTPUT
    finally:
        if args.trace:
            tracing.flush()

    if args.save is not None:
        saved = save_run(args.save, args.candidate.stem, chat_model, catalog, result)
        print(f"Saved the run to {saved}", file=sys.stderr)

    print(result.model_dump_json(indent=2) if args.json else format_result(result))
    return EXIT_OK
