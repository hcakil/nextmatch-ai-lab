import json
from pathlib import Path

import pytest

from evals.loader import RecordLoadError, load_records

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


def make_record(record_id: str = "rec-test") -> dict:
    return {
        "id": record_id,
        "candidate": {
            "name": "Test Candidate",
            "medical_school": "Fictional University",
            "graduation_year": 2021,
            "target_specialty": "Internal Medicine",
            "summary": "Synthetic summary.",
        },
        "faculty": {
            "name": "Test Faculty",
            "title": "Dr.",
            "institution": "Fictional Hospital",
            "department": "Cardiology",
        },
        "publications": [
            {
                "id": "SYN-9001",
                "title": "A synthetic paper",
                "authors": ["Faculty T"],
                "year": 2022,
                "abstract": "Synthetic abstract.",
            }
        ],
        "draft": "Dear Dr. Faculty,\n\nSynthetic draft.",
        "expected": {
            "min_words": 1,
            "max_words": 100,
            "greeting": "Dear Dr. Faculty,",
            "banned_phrases": [],
        },
    }


def write_jsonl(path: Path, lines: list[str]) -> Path:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_loads_valid_records_in_file_order(tmp_path: Path) -> None:
    path = write_jsonl(
        tmp_path / "ok.jsonl",
        [json.dumps(make_record("rec-b")), json.dumps(make_record("rec-a"))],
    )

    records = load_records(path)

    assert [record.id for record in records] == ["rec-b", "rec-a"]


def test_skips_blank_lines(tmp_path: Path) -> None:
    path = write_jsonl(
        tmp_path / "blank.jsonl",
        [json.dumps(make_record("rec-a")), "", json.dumps(make_record("rec-b"))],
    )

    assert len(load_records(path)) == 2


def test_missing_field_names_line_and_field(tmp_path: Path) -> None:
    broken = make_record("rec-b")
    del broken["draft"]
    path = write_jsonl(
        tmp_path / "missing.jsonl",
        [json.dumps(make_record("rec-a")), json.dumps(broken)],
    )

    with pytest.raises(RecordLoadError, match=r":2: field 'draft'"):
        load_records(path)


def test_wrong_type_names_nested_field(tmp_path: Path) -> None:
    broken = make_record()
    broken["publications"][0]["year"] = "not a year"
    path = write_jsonl(tmp_path / "type.jsonl", [json.dumps(broken)])

    with pytest.raises(RecordLoadError, match=r":1: field 'publications.0.year'"):
        load_records(path)


def test_duplicate_id_names_id_and_first_line(tmp_path: Path) -> None:
    path = write_jsonl(
        tmp_path / "dup.jsonl",
        [json.dumps(make_record("rec-a")), json.dumps(make_record("rec-a"))],
    )

    with pytest.raises(RecordLoadError, match=r":2: duplicate id 'rec-a' \(first seen on line 1\)"):
        load_records(path)


def test_invalid_json_names_line(tmp_path: Path) -> None:
    path = write_jsonl(tmp_path / "bad.jsonl", [json.dumps(make_record()), "{not json"])

    with pytest.raises(RecordLoadError, match=r":2: invalid JSON"):
        load_records(path)


def test_synthetic_dataset_loads() -> None:
    records = load_records(DATASET)

    assert len(records) == 5
    assert len({record.id for record in records}) == 5
