import json
from pathlib import Path

from pydantic import ValidationError

from evals.agent_models import AgentCase, SavedRun


class AgentLoadError(ValueError):
    """Raised when a cases file or a saved run cannot be loaded; the message names file and field."""


def _describe(error: ValidationError) -> str:
    parts = []
    for item in error.errors():
        field = ".".join(str(part) for part in item["loc"])
        # A rule that spans fields (such as overlapping lists) has no single field.
        parts.append(f"field '{field}': {item['msg']}" if field else item["msg"])
    return "; ".join(parts)


def load_cases(path: Path) -> list[AgentCase]:
    """Load a JSONL cases file, one case per line, in file order."""
    cases: list[AgentCase] = []
    first_seen: dict[str, int] = {}

    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue

            where = f"{path}:{line_number}"
            try:
                data = json.loads(line)
            except json.JSONDecodeError as error:
                raise AgentLoadError(f"{where}: invalid JSON ({error.msg})") from error

            try:
                case = AgentCase.model_validate(data)
            except ValidationError as error:
                raise AgentLoadError(f"{where}: {_describe(error)}") from error

            if case.id in first_seen:
                raise AgentLoadError(
                    f"{where}: duplicate id '{case.id}' (first seen on line {first_seen[case.id]})"
                )
            first_seen[case.id] = line_number
            cases.append(case)

    return cases


def load_run(path: Path) -> SavedRun:
    """Load one saved-run file."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise AgentLoadError(f"{path}: invalid JSON ({error.msg})") from error

    try:
        return SavedRun.model_validate(data)
    except ValidationError as error:
        raise AgentLoadError(f"{path}: {_describe(error)}") from error


def load_runs(folder: Path) -> list[SavedRun]:
    """Load every `*.json` file in a folder, sorted by file name; one run per candidate."""
    runs: list[SavedRun] = []
    first_seen: dict[str, Path] = {}

    for path in sorted(folder.glob("*.json")):
        run = load_run(path)
        if run.candidate_id in first_seen:
            raise AgentLoadError(
                f"{path}: duplicate candidate id '{run.candidate_id}' "
                f"(first seen in {first_seen[run.candidate_id].name})"
            )
        first_seen[run.candidate_id] = path
        runs.append(run)

    return runs
