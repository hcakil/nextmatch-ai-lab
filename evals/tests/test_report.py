from evals.report import format_report
from evals.results import CheckResult
from evals.runner import RecordReport, RunReport


def passing(name: str) -> CheckResult:
    return CheckResult(check=name, status="pass")


def failing(name: str, reason: str) -> CheckResult:
    return CheckResult(check=name, status="fail", reason=reason)


def test_one_line_per_record_plus_summary() -> None:
    report = RunReport(
        records=[
            RecordReport(id="rec-1", results=[passing("grounding"), passing("length")]),
            RecordReport(id="rec-2", results=[passing("grounding"), passing("length")]),
            RecordReport(id="rec-3", results=[passing("grounding"), passing("length")]),
        ]
    )

    lines = format_report(report).splitlines()

    assert len(lines) == 4
    assert lines[0] == "rec-1  grounding:pass  length:pass"
    assert lines[-1] == "3 of 3 records fully passing; grounding failures: 0"


def test_failures_show_reason_and_summary_counts() -> None:
    report = RunReport(
        records=[
            RecordReport(id="rec-1", results=[passing("grounding"), passing("length")]),
            RecordReport(
                id="rec-2",
                results=[passing("grounding"), failing("length", "300 words, allowed 120-250")],
            ),
            RecordReport(
                id="rec-3",
                results=[failing("grounding", 'cited publication not in record: "Okafor et al., 2019"')],
            ),
        ]
    )

    lines = format_report(report).splitlines()

    assert lines[1] == "rec-2  grounding:pass  length:FAIL (300 words, allowed 120-250)"
    assert 'grounding:FAIL (cited publication not in record: "Okafor et al., 2019")' in lines[2]
    assert lines[3] == "1 of 3 records fully passing; grounding failures: 1"


def test_empty_run_has_only_summary() -> None:
    assert format_report(RunReport(records=[])) == "0 of 0 records fully passing; grounding failures: 0"
