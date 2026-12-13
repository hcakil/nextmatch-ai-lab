from collections.abc import Callable, Sequence

from pydantic import BaseModel, computed_field

from evals.agent_checks import (
    check_clean_output,
    check_expected_program,
    check_forbidden_programs,
    check_search_first,
    check_tool_budget,
)
from evals.agent_models import AgentCase, SavedRun
from evals.results import CheckResult

AgentCheck = Callable[[AgentCase, SavedRun], CheckResult]

AGENT_CHECKS: tuple[AgentCheck, ...] = (
    check_expected_program,
    check_forbidden_programs,
    check_clean_output,
    check_search_first,
    check_tool_budget,
)

# These two say the answer is wrong, so they decide the exit code. The other three describe
# behavior and are reported only, because their thresholds are guesses until there are enough runs.
BLOCKING_CHECKS = frozenset({"expected_program", "forbidden_programs"})


class AgentRunError(ValueError):
    """Raised when saved runs and cases cannot be paired."""


class CaseReport(BaseModel):
    id: str
    missing_run: bool = False
    results: list[CheckResult]  # empty when the run is missing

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


class AgentRunReport(BaseModel):
    models: list[str]
    prompt_versions: list[str]
    cases: list[CaseReport]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total(self) -> int:
        return len(self.cases)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def scored(self) -> int:
        """Cases that had a saved run."""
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
        """For each check, how many scored runs passed it (in check order)."""
        totals: dict[str, int] = {}
        for item in self.cases:
            for result in item.results:
                totals[result.check] = totals.get(result.check, 0) + (1 if result.passed else 0)
        return totals


def run_agent_eval(
    cases: Sequence[AgentCase],
    runs: Sequence[SavedRun],
    checks: Sequence[AgentCheck] = AGENT_CHECKS,
) -> AgentRunReport:
    """Pair every case with the saved run of the same candidate, then run every check."""
    known = {case.id for case in cases}
    for run in runs:
        if run.candidate_id not in known:
            raise AgentRunError(f"saved run for candidate '{run.candidate_id}' has no case")

    by_candidate = {run.candidate_id: run for run in runs}
    reports = []
    for case in cases:
        run = by_candidate.get(case.id)
        if run is None:
            reports.append(CaseReport(id=case.id, missing_run=True, results=[]))
        else:
            reports.append(CaseReport(id=case.id, results=[check(case, run) for check in checks]))

    return AgentRunReport(
        models=sorted({run.model for run in runs}),
        prompt_versions=sorted({run.prompt_version for run in runs}),
        cases=reports,
    )
