"""The claim key: rationales with a hand-written label for every sentence."""

import json
from pathlib import Path

from agent.models import CandidateProfile
from pydantic import BaseModel, Field, ValidationError

from review.evidence import split_sentences
from review.models import Verdict


class CaseFileError(ValueError):
    """The claim file cannot be loaded; the message names the file, the line and the problem."""


class LabeledSentence(BaseModel):
    sentence: str = Field(min_length=1)
    expected: Verdict
    must_flag: bool = False  # the review must not call this sentence supported
    note: str | None = None


class ClaimCase(BaseModel):
    id: str = Field(min_length=1)
    candidate: CandidateProfile
    program_id: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1)
    rationale: str = Field(min_length=1)
    origin: str = Field(min_length=1)  # "saved-run:<run>/<candidate>" or "constructed"
    sentences: list[LabeledSentence] = Field(min_length=1)


def load_cases(path: Path) -> list[ClaimCase]:
    cases: list[ClaimCase] = []
    seen: dict[str, int] = {}
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            where = f"{path}:{number}"
            try:
                case = ClaimCase.model_validate(json.loads(line))
            except json.JSONDecodeError as error:
                raise CaseFileError(f"{where}: invalid JSON ({error.msg})") from error
            except ValidationError as error:
                fields = "; ".join(f"field '{'.'.join(str(p) for p in e['loc'])}': {e['msg']}" for e in error.errors())
                raise CaseFileError(f"{where}: {fields}") from error
            if case.id in seen:
                raise CaseFileError(f"{where}: duplicate id '{case.id}' (first seen on line {seen[case.id]})")
            seen[case.id] = number
            actual = split_sentences(case.rationale)
            labeled = [item.sentence for item in case.sentences]
            if actual != labeled:
                missing = [s for s in actual if s not in labeled]
                extra = [s for s in labeled if s not in actual]
                detail = f"unlabeled sentence: {missing[0]!r}" if missing else f"label for a sentence not in the rationale: {extra[0]!r}" if extra else "labels are not in the order of the sentences"
                raise CaseFileError(f"{where}: case '{case.id}': {detail}")
            cases.append(case)
    return cases
