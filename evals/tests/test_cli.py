import json
from pathlib import Path

import pytest

from evals.cli import EXIT_GROUNDING_FAILED, EXIT_OK, EXIT_USAGE_ERROR, main

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


def first_record() -> dict:
    return json.loads(DATASET.read_text(encoding="utf-8").splitlines()[0])


def write_dataset(path: Path, records: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(record) for record in records) + "\n", encoding="utf-8")
    return path


def test_clean_dataset_exits_zero_and_prints_summary(capsys: pytest.CaptureFixture[str]) -> None:
    code = main([str(DATASET)])

    assert code == EXIT_OK
    assert "5 of 5 records fully passing; grounding failures: 0" in capsys.readouterr().out


def test_grounding_failure_exits_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record = first_record()
    record["draft"] = "Dear Dr. Lindqvist,\n\nI read Okafor et al., 2019, with interest."
    path = write_dataset(tmp_path / "bad.jsonl", [record])

    code = main([str(path)])

    assert code == EXIT_GROUNDING_FAILED
    assert "Okafor et al., 2019" in capsys.readouterr().out


def test_length_failure_alone_exits_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record = first_record()
    record["expected"]["min_words"] = 10
    record["expected"]["max_words"] = 20
    path = write_dataset(tmp_path / "long.jsonl", [record])

    code = main([str(path)])

    assert code == EXIT_OK
    assert "length:FAIL" in capsys.readouterr().out


def test_missing_file_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main([str(tmp_path / "nope.jsonl")])

    assert code == EXIT_USAGE_ERROR
    assert "nope.jsonl" in capsys.readouterr().err


def test_invalid_record_exits_two_with_location(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record = first_record()
    del record["draft"]
    path = write_dataset(tmp_path / "invalid.jsonl", [record])

    code = main([str(path)])

    assert code == EXIT_USAGE_ERROR
    assert ":1: field 'draft'" in capsys.readouterr().err


def test_output_option_writes_json(tmp_path: Path) -> None:
    out = tmp_path / "results.json"

    main([str(DATASET), "--output", str(out)])

    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["total"] == 5
    assert data["grounding_failures"] == 0


def test_no_output_file_unless_requested(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)

    main([str(DATASET)])

    assert list(tmp_path.iterdir()) == []
