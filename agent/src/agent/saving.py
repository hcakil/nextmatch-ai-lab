import hashlib
import json
from pathlib import Path

from langchain_core.language_models.chat_models import BaseChatModel

from agent import prompt
from agent.catalog import Catalog
from agent.models import RecommendationResult
from agent.tools import build_tools

VERSION_LENGTH = 8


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
        "result": result.model_dump(mode="json"),
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{candidate_id}.json"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path
