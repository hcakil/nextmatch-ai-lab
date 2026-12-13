import ast
import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

from langchain_core.language_models.chat_models import BaseChatModel

from agent import prompt
from agent.catalog import Catalog
from agent.models import RecommendationResult
from agent.tools import build_tools

VERSION_LENGTH = 8

# The modules that decide how a run behaves: what the model sees, what a search returns, how a run is
# cut off, the shape of the final answer and how it is validated. They sit next to this file.
CODE_MODULES = ("graph.py", "tools.py", "catalog.py", "validation.py", "prompt.py", "models.py")


class CodeVersionError(RuntimeError):
    """Raised when a module that goes into the code version cannot be read or parsed."""


def prompt_version(catalog: Catalog) -> str:
    """A short hash of every instruction text the model receives.

    It covers the system prompt, the final-answer request, and each tool's name, description
    and argument schema. Editing any of them changes the version, so a saved run always says
    which instructions produced it. Tool output (such as the empty-search hint) is not included.
    """
    parts = [prompt.SYSTEM_PROMPT, prompt.FINAL_REQUEST]
    for tool in build_tools(catalog):
        parts.append(tool.name)
        parts.append(tool.description)
        parts.append(json.dumps(tool.args, sort_keys=True))
    digest = hashlib.sha256("\n\x00\n".join(parts).encode("utf-8")).hexdigest()
    return digest[:VERSION_LENGTH]


def code_version(modules: Sequence[Path] | None = None) -> str:
    """A short hash of the code that decides how a run behaves.

    Each module is parsed and hashed as its syntax tree (`ast.dump`), so editing a comment or the
    whitespace does not change the version and editing the code does. It complements `prompt_version`,
    which covers the instruction text but not the graph or what a tool returns. `modules` is for tests;
    by default the modules listed in CODE_MODULES are used.
    """
    paths = list(modules) if modules is not None else [Path(__file__).parent / name for name in CODE_MODULES]
    dumps = []
    for path in paths:
        try:
            dumps.append(ast.dump(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))))
        except (OSError, SyntaxError) as error:
            raise CodeVersionError(f"Cannot compute the code version from {path}: {error}") from error
    digest = hashlib.sha256("\n\x00\n".join(dumps).encode("utf-8")).hexdigest()
    return digest[:VERSION_LENGTH]


def model_name(model: BaseChatModel) -> str:
    """The model name for a saved run: the model's own name, else its class name (test fakes)."""
    return getattr(model, "model", None) or type(model).__name__


def save_run(
    folder: Path,
    candidate_id: str,
    model: BaseChatModel,
    catalog: Catalog,
    result: RecommendationResult,
) -> Path:
    """Write one run as `<folder>/<candidate_id>.json` and return the path."""
    data = {
        "candidate_id": candidate_id,
        "model": model_name(model),
        "prompt_version": prompt_version(catalog),
        "code_version": code_version(),
        "result": result.model_dump(mode="json"),
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{candidate_id}.json"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path
