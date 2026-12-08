from pathlib import Path

import pytest

from evals.checks import check_banned_phrases, check_greeting, check_length
from evals.loader import load_records
from evals.models import Record

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


@pytest.fixture(scope="module")
def records() -> dict[str, Record]:
    return {record.id: record for record in load_records(DATASET)}


def with_draft(record: Record, draft: str) -> Record:
    return record.model_copy(update={"draft": draft})


def with_expected(record: Record, **changes: object) -> Record:
    return record.model_copy(update={"expected": record.expected.model_copy(update=changes)})


def test_synthetic_records_pass_all_three(records: dict[str, Record]) -> None:
    for record in records.values():
        for check in (check_length, check_greeting, check_banned_phrases):
            result = check(record)
            assert result.passed, (record.id, result.check, result.reason)


# length


def test_length_within_range_passes(records: dict[str, Record]) -> None:
    record = with_expected(records["rec-001"], min_words=100, max_words=200)

    assert check_length(record).passed


def test_length_too_long_reports_counts(records: dict[str, Record]) -> None:
    record = with_expected(records["rec-001"], min_words=10, max_words=50)

    result = check_length(record)

    assert not result.passed
    assert result.reason == "154 words, allowed 10-50"


def test_length_too_short_fails(records: dict[str, Record]) -> None:
    record = with_expected(records["rec-001"], min_words=200, max_words=250)

    assert not check_length(record).passed


def test_length_range_is_inclusive(records: dict[str, Record]) -> None:
    record = with_expected(records["rec-001"], min_words=154, max_words=154)

    assert check_length(record).passed


# greeting


def test_greeting_present_passes(records: dict[str, Record]) -> None:
    assert check_greeting(records["rec-001"]).passed


def test_greeting_missing_fails(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-001"], "Hey! I want to join your team.")

    result = check_greeting(record)

    assert not result.passed
    assert "Dear Dr. Lindqvist," in result.reason


def test_greeting_ignores_leading_whitespace(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-001"], "\n  Dear Dr. Lindqvist,\n\nHello.")

    assert check_greeting(record).passed


def test_greeting_must_be_at_the_start(records: dict[str, Record]) -> None:
    record = with_draft(records["rec-001"], "Hello. Dear Dr. Lindqvist,\n\nHello.")

    assert not check_greeting(record).passed


# banned phrases


def test_banned_phrase_found_and_named(records: dict[str, Record]) -> None:
    record = with_draft(
        records["rec-001"], "Dear Dr. Lindqvist,\n\nI am your biggest fan and this is my DREAM PROGRAM."
    )

    result = check_banned_phrases(record)

    assert not result.passed
    assert '"biggest fan"' in result.reason
    assert '"dream program"' in result.reason


def test_no_banned_phrase_passes(records: dict[str, Record]) -> None:
    assert check_banned_phrases(records["rec-001"]).passed


def test_empty_banned_list_passes(records: dict[str, Record]) -> None:
    record = with_expected(records["rec-001"], banned_phrases=[])

    assert check_banned_phrases(record).passed
