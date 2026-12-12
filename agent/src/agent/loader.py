import json
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from agent.models import Program, Publication

ModelT = TypeVar("ModelT", bound=BaseModel)


class CatalogLoadError(ValueError):
    """Raised when a catalog file cannot be loaded; the message names file, line and field."""


def _describe(error: ValidationError) -> str:
    parts = []
    for item in error.errors():
        field = ".".join(str(part) for part in item["loc"]) or "<entry>"
        parts.append(f"field '{field}': {item['msg']}")
    return "; ".join(parts)


def _load_jsonl(path: Path, model: type[ModelT]) -> list[tuple[int, ModelT]]:
    """Load one model per non-empty line, in file order, with 1-based line numbers."""
    entries: list[tuple[int, ModelT]] = []
    first_seen: dict[str, int] = {}

    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            where = f"{path.name}, line {line_number}"
            try:
                data = json.loads(line)
            except json.JSONDecodeError as error:
                raise CatalogLoadError(f"{where}: invalid JSON ({error.msg})") from error
            try:
                entry = model.model_validate(data)
            except ValidationError as error:
                raise CatalogLoadError(f"{where}: {_describe(error)}") from error

            entry_id = entry.id  # type: ignore[attr-defined]
            if entry_id in first_seen:
                raise CatalogLoadError(
                    f"{where}: duplicate id '{entry_id}' "
                    f"(first seen on line {first_seen[entry_id]})"
                )
            first_seen[entry_id] = line_number
            entries.append((line_number, entry))

    return entries


def load_programs(path: Path) -> list[Program]:
    """Load the program catalog, one program per line, in file order."""
    return [program for _, program in _load_jsonl(path, Program)]


def load_publications(path: Path, programs: list[Program]) -> list[Publication]:
    """Load publications and check that each one points to a program in the catalog."""
    known_ids = {program.id for program in programs}
    publications: list[Publication] = []
    for line_number, publication in _load_jsonl(path, Publication):
        if publication.program_id not in known_ids:
            raise CatalogLoadError(
                f"{path.name}, line {line_number}: publication '{publication.id}' "
                f"names unknown program id '{publication.program_id}'"
            )
        publications.append(publication)
    return publications
