"""The scripted conversations: what the user says and what the service is expected to do each turn."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, model_validator


class CaseFileError(ValueError):
    """Raised when the cases file cannot be used; the message names the line or the case."""


class CaseTurn(BaseModel):
    message: str = Field(min_length=1)
    expect: Literal["needs_info", "recommendations", "answer"]
    missing: Literal["specialty", "visa"] | None = None

    @model_validator(mode="after")
    def check_missing(self) -> "CaseTurn":
        if self.expect == "needs_info" and self.missing is None:
            raise ValueError("a needs_info turn must name the missing field")
        if self.expect != "needs_info" and self.missing is not None:
            raise ValueError("only a needs_info turn names a missing field")
        return self


class ChatCase(BaseModel):
    id: str = Field(min_length=1)
    answer_key: str = Field(min_length=1)  # an id in agent_cases.jsonl
    turns: list[CaseTurn] = Field(min_length=1)


def answer_key_ids(agent_cases_path: Path) -> set[str]:
    try:
        lines = agent_cases_path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise CaseFileError(f"cannot read the answer key file: {error}") from error
    return {json.loads(line)["id"] for line in lines if line.strip()}


def load_cases(path: Path, agent_cases_path: Path) -> list[ChatCase]:
    """Load and check the cases. Every answer key must exist in `agent_cases_path`."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise CaseFileError(f"cannot read the cases file: {error}") from error
    known = answer_key_ids(agent_cases_path)

    cases: list[ChatCase] = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            case = ChatCase.model_validate_json(line)
        except ValidationError as error:
            problems = "; ".join(f"{'.'.join(str(p) for p in item['loc'])}: {item['msg']}" for item in error.errors())
            raise CaseFileError(f"{path.name} line {number}: {problems}") from error
        if case.answer_key not in known:
            raise CaseFileError(f"case '{case.id}': unknown answer key '{case.answer_key}'")
        if any(other.id == case.id for other in cases):
            raise CaseFileError(f"case '{case.id}' appears twice")
        cases.append(case)
    if not cases:
        raise CaseFileError(f"{path.name} has no cases")
    return cases
