from pathlib import Path

from evals.agent_runner import AgentRunReport
from evals.results import CheckResult


def _format_result(result: CheckResult) -> str:
    if result.passed:
        return f"{result.check}:pass"
    return f"{result.check}:FAIL ({result.reason})"


def format_agent_report(report: AgentRunReport) -> str:
    """One line per case, then the model and prompt version, the per-check counts and a summary."""
    lines = []
    for item in report.cases:
        if item.missing_run:
            lines.append(f"{item.id}  NO SAVED RUN")
        else:
            lines.append(f"{item.id}  " + "  ".join(_format_result(result) for result in item.results))

    lines.append("")
    lines.append(f"model: {', '.join(report.models) or '-'}  prompt: {', '.join(report.prompt_versions) or '-'}")
    for check, passing in report.check_totals.items():
        lines.append(f"{check}: {passing} of {report.scored} passing")
    lines.append(
        f"{report.fully_passing} of {report.total} cases fully passing; "
        f"blocking failures: {report.blocking_failures}"
    )
    return "\n".join(lines)


def write_agent_json(report: AgentRunReport, path: Path) -> None:
    """Write every case's check results, the model, the prompt version and the totals as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
