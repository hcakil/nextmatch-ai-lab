from pathlib import Path

import pytest

from evals.checks import check_grounding
from evals.loader import load_records
from evals.models import Record

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


@pytest.fixture(scope="module")
def records() -> dict[str, Record]:
    return {record.id: record for record in load_records(DATASET)}


def with_draft(record: Record, draft: str) -> Record:
    return record.model_copy(update={"draft": draft})


def test_every_synthetic_record_is_grounded(records: dict[str, Record]) -> None:
    for record in records.values():
        result = check_grounding(record)
        assert result.passed, (record.id, result.reason)


def test_fabricated_citation_fails_and_is_named(records: dict[str, Record]) -> None:
    record = with_draft(
        records["rec-003"],
        "Dear Dr. Oyelaran,\n\nI read Okafor et al., 2019, with interest.",
    )

    result = check_grounding(record)

    assert not result.passed
    assert '"Okafor et al., 2019"' in result.reason


def test_right_author_wrong_year_fails(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-003"], "Dear Dr. Oyelaran,\n\nSee Oyelaran et al., 2018.")

    assert not check_grounding(record).passed


def test_second_author_is_not_a_match(records: dict[str, Record]) -> None:
    # SYN-0002 is "Brandt S, Lindqvist H"; only the first author counts.
    record = with_draft(records["rec-001"], "Dear Dr. Lindqvist,\n\nSee Lindqvist (2020).")

    assert not check_grounding(record).passed


def test_unknown_identifier_fails(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-002"], "Dear Dr. Raman,\n\nYour trial (SYN-9999) was useful.")

    result = check_grounding(record)

    assert not result.passed
    assert '"SYN-9999"' in result.reason


def test_known_identifier_passes(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-002"], "Dear Dr. Raman,\n\nYour trial (SYN-0003) was useful.")

    assert check_grounding(record).passed


def test_matching_is_case_insensitive(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-005"], "Dear Dr. Whitfield,\n\nSee Whitfield (2020) and syn-0008.")

    assert check_grounding(record).passed


def test_no_citations_passes(records: dict[str, Record]) -> None:
    assert check_grounding(records["rec-004"]).passed


def test_all_missing_citations_are_listed(records: dict[str, Record]) -> None:
    record = with_draft(
        records["rec-003"],
        "Dear Dr. Oyelaran,\n\nSee Okafor et al., 2019 and Nguyen (2020).",
    )

    result = check_grounding(record)

    assert '"Okafor et al., 2019"' in result.reason
    assert '"Nguyen (2020)"' in result.reason
