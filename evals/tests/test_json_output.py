import json
from pathlib import Path

from evals.report import write_json
from evals.results import CheckResult
from evals.runner import RecordReport, RunReport


def make_report() -> RunReport:
    return RunReport(
        records=[
            RecordReport(
                id="rec-1",
                results=[
                    CheckResult(check="grounding", status="pass"),
                    CheckResult(check="length", status="pass"),
                ],
            ),
            RecordReport(
                id="rec-2",
                results=[
                    CheckResult(check="grounding", status="fail", reason='cited publication not in record: "X (2020)"'),
                    CheckResult(check="length", status="pass"),
                ],
            ),
        ]
    )


def test_json_has_every_record_and_check(tmp_path: Path) -> None:
    out = tmp_path / "results.json"

    write_json(make_report(), out)
    data = json.loads(out.read_text(encoding="utf-8"))

    assert [record["id"] for record in data["records"]] == ["rec-1", "rec-2"]
    assert [result["check"] for result in data["records"][1]["results"]] == ["grounding", "length"]
    assert data["records"][1]["results"][0]["status"] == "fail"
    assert "X (2020)" in data["records"][1]["results"][0]["reason"]


def test_json_has_summary_totals(tmp_path: Path) -> None:
    out = tmp_path / "results.json"

    write_json(make_report(), out)
    data = json.loads(out.read_text(encoding="utf-8"))

    assert data["total"] == 2
    assert data["fully_passing"] == 1
    assert data["grounding_failures"] == 1
    assert data["records"][0]["passed"] is True
    assert data["records"][1]["grounding_failed"] is True


def test_output_directory_is_created(tmp_path: Path) -> None:
    out = tmp_path / "nested" / "dir" / "results.json"

    write_json(make_report(), out)

    assert out.exists()
