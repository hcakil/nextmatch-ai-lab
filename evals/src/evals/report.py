from pathlib import Path

from evals.results import CheckResult
from evals.runner import RunReport


def _format_result(result: CheckResult) -> str:
    if result.passed:
        return f"{result.check}:pass"
    return f"{result.check}:FAIL ({result.reason})"


def format_report(report: RunReport) -> str:
    """One line per record (id plus every check result), then a summary line."""
    lines = [
        f"{item.id}  " + "  ".join(_format_result(result) for result in item.results)
        for item in report.records
    ]
    lines.append(
        f"{report.fully_passing} of {report.total} records fully passing; "
        f"grounding failures: {report.grounding_failures}"
    )
    return "\n".join(lines)


def write_json(report: RunReport, path: Path) -> None:
    """Write every record's check results plus the summary totals as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
