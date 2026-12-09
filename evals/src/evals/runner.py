from collections.abc import Callable, Sequence

from pydantic import BaseModel, computed_field

from evals.checks import (
    check_banned_phrases,
    check_greeting,
    check_grounding,
    check_length,
)
from evals.models import Record
from evals.results import CheckResult

Check = Callable[[Record], CheckResult]

ALL_CHECKS: tuple[Check, ...] = (
    check_grounding,
    check_length,
    check_greeting,
    check_banned_phrases,
)


class RecordReport(BaseModel):
    id: str
    results: list[CheckResult]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def passed(self) -> bool:
        return all(result.passed for result in self.results)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def grounding_failed(self) -> bool:
        return any(result.check == "grounding" and not result.passed for result in self.results)


class RunReport(BaseModel):
    records: list[RecordReport]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total(self) -> int:
        return len(self.records)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def fully_passing(self) -> int:
        return sum(1 for report in self.records if report.passed)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def grounding_failures(self) -> int:
        return sum(1 for report in self.records if report.grounding_failed)


def run_records(records: Sequence[Record], checks: Sequence[Check] = ALL_CHECKS) -> RunReport:
    """Run every check on every record, keeping file order."""
    return RunReport(
        records=[
            RecordReport(id=record.id, results=[check(record) for check in checks])
            for record in records
        ]
    )
