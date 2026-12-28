import json
from pathlib import Path

from pydantic import ValidationError

from evals.agent_loader import AgentLoadError, _describe
from evals.chat_models import ChatCase, SavedTranscript


class ChatLoadError(AgentLoadError):
    """Raised when a chat cases file or a saved transcript cannot be loaded."""


def load_chat_cases(path: Path) -> list[ChatCase]:
    """Load a JSONL file of scripted conversations, one per line, in file order."""
    cases: list[ChatCase] = []
    first_seen: dict[str, int] = {}

    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue

            where = f"{path}:{line_number}"
            try:
                data = json.loads(line)
            except json.JSONDecodeError as error:
                raise ChatLoadError(f"{where}: invalid JSON ({error.msg})") from error

            try:
                case = ChatCase.model_validate(data)
            except ValidationError as error:
                raise ChatLoadError(f"{where}: {_describe(error)}") from error

            if case.id in first_seen:
                raise ChatLoadError(f"{where}: duplicate id '{case.id}' (first seen on line {first_seen[case.id]})")
            first_seen[case.id] = line_number
            cases.append(case)

    return cases


def load_transcripts(folder: Path) -> list[SavedTranscript]:
    """Load every `*.json` file in a folder, sorted by file name; one transcript per case."""
    transcripts: list[SavedTranscript] = []
    first_seen: dict[str, Path] = {}

    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ChatLoadError(f"{path}: invalid JSON ({error.msg})") from error
        try:
            transcript = SavedTranscript.model_validate(data)
        except ValidationError as error:
            raise ChatLoadError(f"{path}: {_describe(error)}") from error

        if transcript.case_id in first_seen:
            raise ChatLoadError(
                f"{path}: duplicate case id '{transcript.case_id}' (first seen in {first_seen[transcript.case_id].name})"
            )
        first_seen[transcript.case_id] = path
        transcripts.append(transcript)

    return transcripts
