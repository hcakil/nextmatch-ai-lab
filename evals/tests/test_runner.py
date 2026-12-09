from pathlib import Path

import pytest

from evals.loader import load_records
from evals.models import Record
from evals.runner import ALL_CHECKS, run_records

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


@pytest.fixture(scope="module")
def records() -> list[Record]:
    return load_records(DATASET)


def test_every_record_gets_every_check(records: list[Record]) -> None:
    report = run_records(records)

    assert [item.id for item in report.records] == [record.id for record in records]
    for item in report.records:
        assert [result.check for result in item.results] == [
            "grounding",
            "length",
            "greeting",
            "banned_phrases",
        ]
    assert len(ALL_CHECKS) == 4


def test_synthetic_dataset_fully_passes(records: list[Record]) -> None:
    report = run_records(records)

    assert report.total == 5
    assert report.fully_passing == 5
    assert report.grounding_failures == 0


def test_length_failure_does_not_count_as_grounding_failure(records: list[Record]) -> None:
    too_strict = records[0].expected.model_copy(update={"min_words": 10, "max_words": 20})
    broken = records[0].model_copy(update={"expected": too_strict})

    report = run_records([broken, records[1]])

    assert report.total == 2
    assert report.fully_passing == 1
    assert report.grounding_failures == 0


def test_grounding_failure_is_counted(records: list[Record]) -> None:
    fabricated = records[2].model_copy(
        update={"draft": "Dear Dr. Oyelaran,\n\nI read Okafor et al., 2019."}
    )

    report = run_records([records[0], fabricated])

    assert report.grounding_failures == 1
    assert report.records[1].grounding_failed
    assert not report.records[0].grounding_failed
