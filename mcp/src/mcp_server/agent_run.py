"""Run the Program Fit Agent with its tool calls going through the MCP server.

    uv run python -m mcp_server.agent_run <candidate.json | folder> --save <run folder>

The agent is the one in `agent/`, unchanged. Runs are saved in the same format as local runs, so
`python -m evals agent` scores them with the same answer key.
"""

import argparse
import sys
from pathlib import Path

from agent.graph import InvalidModelOutputError, run_agent
from agent.llm import MissingCredentialsError, load_model
from agent.loader import CatalogLoadError, load_programs, load_publications
from agent.models import CandidateProfile
from agent.saving import save_run
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import ValidationError

from mcp_server.bridge import BridgeError, McpBridge, McpCatalog, ServerEffects, server_parameters
from mcp_server.server import DEFAULT_DATA_DIR

EXIT_OK = 0
EXIT_INVALID_MODEL_OUTPUT = 1
EXIT_USAGE = 2
EXIT_SERVER = 3


def find_candidates(path: Path) -> list[Path]:
    if path.is_dir():
        files = sorted(path.glob("*.json"))
        if not files:
            raise ValueError(f"no .json candidate files in {path}")
        return files
    return [path]


def load_candidate(path: Path) -> CandidateProfile:
    try:
        return CandidateProfile.model_validate_json(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(f"cannot read the candidate file: {error}") from error
    except ValidationError as error:
        fields = "; ".join(
            f"field '{'.'.join(str(p) for p in item['loc'])}': {item['msg']}" for item in error.errors()
        )
        raise ValueError(f"invalid candidate file {path.name}: {fields}") from error


def describe(effects: ServerEffects) -> str:
    return (
        f"searches {effects.searches}, returned the largest allowed number {effects.capped_searches}, "
        f"rejected by the server {len(effects.rejected)}"
    )


def main(argv: list[str] | None = None, model: BaseChatModel | None = None) -> int:
    """`model` lets tests pass a scripted model."""
    parser = argparse.ArgumentParser(
        prog="python -m mcp_server.agent_run",
        description="Run the agent with its tools served by the MCP server.",
    )
    parser.add_argument("candidate", type=Path, help="a candidate JSON file, or a folder of them")
    parser.add_argument("--save", type=Path, required=True, metavar="DIR", help="folder for the saved runs")
    parser.add_argument(
        "--data-dir", type=Path, default=DEFAULT_DATA_DIR,
        help="folder with programs.jsonl and program_publications.jsonl",
    )
    args = parser.parse_args(argv)

    # Everything that can be wrong is checked before the first model call.
    try:
        paths = find_candidates(args.candidate)
        candidates = [(path, load_candidate(path)) for path in paths]
    except ValueError as error:
        print(error, file=sys.stderr)
        return EXIT_USAGE

    try:
        programs = load_programs(args.data_dir / "programs.jsonl")
        publications = load_publications(args.data_dir / "program_publications.jsonl", programs)
    except (OSError, CatalogLoadError) as error:
        print(f"Cannot load the catalog: {error}", file=sys.stderr)
        return EXIT_USAGE

    try:
        args.save.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        print(f"Cannot create the save folder: {error}", file=sys.stderr)
        return EXIT_USAGE

    try:
        chat_model = model or load_model()
    except MissingCredentialsError as error:
        print(str(error), file=sys.stderr)
        return EXIT_USAGE

    total = ServerEffects()
    failed: list[str] = []
    try:
        with McpBridge(server_parameters(args.data_dir)) as bridge:
            catalog = McpCatalog(programs, publications, bridge)
            for path, candidate in candidates:
                catalog.effects = ServerEffects()
                try:
                    result = run_agent(candidate, catalog, chat_model)
                except InvalidModelOutputError as error:
                    print(f"{path.stem}: {error}", file=sys.stderr)
                    failed.append(path.stem)
                    continue
                saved = save_run(args.save, path.stem, chat_model, catalog, result)
                print(f"{path.stem}: saved {saved}; {describe(catalog.effects)}", file=sys.stderr)
                total.searches += catalog.effects.searches
                total.capped_searches += catalog.effects.capped_searches
                total.rejected += catalog.effects.rejected
    except BridgeError as error:
        # Runs saved before the failure stay; nothing is turned into an empty result.
        print(f"MCP server failure: {error}", file=sys.stderr)
        return EXIT_SERVER

    print(f"Through the server, all runs: {describe(total)}", file=sys.stderr)
    for message in total.rejected:
        print(f"  rejected: {message}", file=sys.stderr)
    if failed:
        print(f"No saved run (the model's final answer was invalid): {', '.join(failed)}", file=sys.stderr)
        return EXIT_INVALID_MODEL_OUTPUT
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
