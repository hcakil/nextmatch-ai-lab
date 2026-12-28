"""Versions of a saved run: what the reviewer was told and the code around it."""

import ast
import hashlib
from pathlib import Path

from agent.catalog import Catalog
from agent.saving import code_version as agent_code_version
from agent.saving import prompt_version as agent_prompt_version

from review import reviewer

MODULES = ("models.py", "evidence.py", "reviewer.py", "supervisor.py")


def _digest(parts: list[str]) -> str:
    return hashlib.sha256("\n\x00\n".join(parts).encode("utf-8")).hexdigest()[:8]


def prompt_version(catalog: Catalog) -> str:
    """The agent's prompt version and the reviewer's instruction text."""
    return _digest([agent_prompt_version(catalog), reviewer.REVIEW_PROMPT])


def code_version() -> str:
    """The agent's code version and the syntax trees of the review modules (comments and spacing do not count)."""
    folder = Path(__file__).parent
    dumps = [ast.dump(ast.parse((folder / name).read_text(encoding="utf-8"))) for name in MODULES]
    return _digest([agent_code_version(), *dumps])
