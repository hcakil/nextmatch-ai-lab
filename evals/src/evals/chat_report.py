from pathlib import Path

from evals.agent_report import _format_result
from evals.chat_runner import ChatRunReport


def format_chat_report(report: ChatRunReport) -> str:
    """One line per case, then the model and prompt version, the per-check counts and a summary."""
    lines = []
    for item in report.cases:
        if item.missing_run:
            lines.append(f"{item.id}  NO SAVED TRANSCRIPT")
        else:
            lines.append(f"{item.id}  " + "  ".join(_format_result(result) for result in item.results))

    lines.append("")
    lines.append(f"model: {', '.join(report.models) or '-'}  prompt: {', '.join(report.prompt_versions) or '-'}")
    for check, passing in report.check_totals.items():
        lines.append(f"{check}: {passing} of {report.scored} passing")
    lines.append(
        f"{report.fully_passing} of {report.total} cases fully passing; blocking failures: {report.blocking_failures}"
    )
    return "\n".join(lines)


def write_chat_json(report: ChatRunReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
