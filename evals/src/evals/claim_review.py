"""Score saved reviewer runs against the claim key. No model call.

This module reads the key and the saved runs by their own small models, so `evals` does not import `review/`.
"""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

Verdict = Literal["supported", "partly", "unsupported"]


class ClaimLoadError(ValueError):
    """A key or run file cannot be used; the message names the file."""


class KeySentence(BaseModel):
    sentence: str
    expected: Verdict
    must_flag: bool = False


class KeyCase(BaseModel):
    id: str = Field(min_length=1)
    sentences: list[KeySentence] = Field(min_length=1)


class RunSentence(BaseModel):
    sentence: str
    verdict: Verdict


class ClaimRun(BaseModel):
    case_id: str = Field(min_length=1)
    model: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    sentences: list[RunSentence]


class RunScore(BaseModel):
    name: str
    model: str
    prompt_version: str
    sentences: int
    exact: int  # the verdict equals the label
    bad_labeled: int  # labeled partly or unsupported
    bad_flagged: int  # ... and not called supported
    supported_labeled: int
    false_alarms: int  # labeled supported but called partly or unsupported
    must_flag_missed: list[str]  # "case-id: sentence"
    missing_cases: list[str]


class ClaimReport(BaseModel):
    runs: list[RunScore]

    @property
    def blocking_failures(self) -> int:
        return sum(len(run.must_flag_missed) + len(run.missing_cases) for run in self.runs)


def load_key(path: Path) -> list[KeyCase]:
    cases = []
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                cases.append(KeyCase.model_validate(json.loads(line)))
            except (json.JSONDecodeError, ValidationError) as error:
                raise ClaimLoadError(f"{path}:{number}: not a claim case ({type(error).__name__})") from error
    return cases


def load_run(folder: Path) -> dict[str, ClaimRun]:
    if not folder.is_dir():
        raise ClaimLoadError(f"{folder}: not a folder of saved reviewer runs")
    runs = {}
    for path in sorted(folder.glob("*.json")):
        try:
            run = ClaimRun.model_validate_json(path.read_text(encoding="utf-8"))
        except ValidationError as error:
            raise ClaimLoadError(f"{path}: not a saved reviewer run ({error.errors()[0]['msg']})") from error
        runs[run.case_id] = run
    if not runs:
        raise ClaimLoadError(f"{folder}: no saved reviewer runs")
    return runs


def score_run(key: list[KeyCase], folder: Path) -> RunScore:
    runs = load_run(folder)
    unknown = sorted(set(runs) - {case.id for case in key})
    if unknown:
        raise ClaimLoadError(f"{folder}: run for a case that is not in the key: {unknown[0]}")
    score = RunScore(
        name=folder.name, model="", prompt_version="", sentences=0, exact=0, bad_labeled=0, bad_flagged=0,
        supported_labeled=0, false_alarms=0, must_flag_missed=[], missing_cases=[],
    )
    for case in key:
        run = runs.get(case.id)
        if run is None:
            score.missing_cases.append(case.id)
            continue
        if [s.sentence for s in run.sentences] != [s.sentence for s in case.sentences]:
            raise ClaimLoadError(f"{folder}/{case.id}.json: the sentences differ from the key (a run of another version of the key?)")
        score.model, score.prompt_version = run.model, run.prompt_version
        for label, got in zip(case.sentences, run.sentences):
            score.sentences += 1
            score.exact += got.verdict == label.expected
            if label.expected == "supported":
                score.supported_labeled += 1
                score.false_alarms += got.verdict != "supported"
            else:
                score.bad_labeled += 1
                score.bad_flagged += got.verdict != "supported"
            if label.must_flag and got.verdict == "supported":
                score.must_flag_missed.append(f"{case.id}: {label.sentence}")
    return score


def score_runs(key: list[KeyCase], folders: list[Path]) -> ClaimReport:
    return ClaimReport(runs=[score_run(key, folder) for folder in folders])


def format_report(report: ClaimReport) -> str:
    lines = []
    for run in report.runs:
        lines.append(f"{run.name}  model: {run.model or '-'}  prompt: {run.prompt_version or '-'}")
        lines.append(
            f"  flagged {run.bad_flagged} of {run.bad_labeled} sentences labeled partly or unsupported; "
            f"false alarms {run.false_alarms} of {run.supported_labeled} labeled supported; "
            f"exact label {run.exact} of {run.sentences}"
        )
        for missed in run.must_flag_missed:
            lines.append(f"  MUST FLAG, NOT FLAGGED: {missed}")
        for case in run.missing_cases:
            lines.append(f"  NO SAVED RUN: {case}")
    total = lambda name: sum(getattr(run, name) for run in report.runs)  # noqa: E731
    lines.append("")
    lines.append(
        f"all runs: flagged {total('bad_flagged')} of {total('bad_labeled')}; false alarms {total('false_alarms')} of "
        f"{total('supported_labeled')}; exact label {total('exact')} of {total('sentences')}; "
        f"blocking failures: {report.blocking_failures}"
    )
    return "\n".join(lines)
