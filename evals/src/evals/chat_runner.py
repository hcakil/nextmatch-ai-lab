from collections.abc import Callable, Sequence

from pydantic import BaseModel, computed_field

from evals.agent_models import AgentCase
from evals.chat_checks import (
    check_asks_for_missing,
    check_expected_program,
    check_follow_up_replies,
    check_forbidden_programs,
    check_turn_statuses,
)
from evals.chat_models import ChatCase, SavedTranscript
from evals.results import CheckResult

ChatCheck = Callable[[ChatCase, AgentCase, SavedTranscript], CheckResult]

CHAT_CHECKS: tuple[ChatCheck, ...] = (
    check_asks_for_missing,
    check_expected_program,
    check_forbidden_programs,
    check_turn_statuses,
    check_follow_up_replies,
)

# These three say the conversation went wrong, so they decide the exit code. The other two describe
# behavior and are reported only.
BLOCKING_CHECKS = frozenset({"asks_for_missing", "expected_program", "forbidden_programs"})


class ChatRunError(ValueError):
    """Raised when cases, answer keys and transcripts cannot be paired."""


class ChatCaseReport(BaseModel):
    id: str
    missing_run: bool = False
    results: list[CheckResult]  # empty when the transcript is missing

    @computed_field  # type: ignore[prop-decorator]
    @property
    def passed(self) -> bool:
        return not self.missing_run and all(result.passed for result in self.results)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def blocking_failed(self) -> bool:
        if self.missing_run:
            return True
        return any(result.check in BLOCKING_CHECKS and not result.passed for result in self.results)


class ChatRunReport(BaseModel):
    models: list[str]
    prompt_versions: list[str]
    cases: list[ChatCaseReport]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total(self) -> int:
        return len(self.cases)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def scored(self) -> int:
        return sum(1 for item in self.cases if not item.missing_run)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def fully_passing(self) -> int:
        return sum(1 for item in self.cases if item.passed)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def blocking_failures(self) -> int:
        return sum(1 for item in self.cases if item.blocking_failed)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def check_totals(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for item in self.cases:
            for result in item.results:
                totals[result.check] = totals.get(result.check, 0) + (1 if result.passed else 0)
        return totals


def run_chat_eval(
    cases: Sequence[ChatCase],
    keys: Sequence[AgentCase],
    transcripts: Sequence[SavedTranscript],
    checks: Sequence[ChatCheck] = CHAT_CHECKS,
) -> ChatRunReport:
    """Pair every case with its answer key and its transcript, then run every check."""
    key_by_id = {key.id: key for key in keys}
    for case in cases:
        if case.answer_key not in key_by_id:
            raise ChatRunError(f"case '{case.id}': unknown answer key '{case.answer_key}'")

    known = {case.id for case in cases}
    for transcript in transcripts:
        if transcript.case_id not in known:
            raise ChatRunError(f"transcript for case '{transcript.case_id}' has no case")

    by_case = {transcript.case_id: transcript for transcript in transcripts}
    reports = []
    for case in cases:
        transcript = by_case.get(case.id)
        if transcript is None:
            reports.append(ChatCaseReport(id=case.id, missing_run=True, results=[]))
            continue
        if len(transcript.turns) != len(case.turns):
            raise ChatRunError(
                f"transcript for case '{case.id}' has {len(transcript.turns)} turns, the case has {len(case.turns)}"
            )
        key = key_by_id[case.answer_key]
        reports.append(ChatCaseReport(id=case.id, results=[check(case, key, transcript) for check in checks]))

    return ChatRunReport(
        models=sorted({item.model for item in transcripts}),
        prompt_versions=sorted({item.prompt_version for item in transcripts}),
        cases=reports,
    )
