from evals.agent_models import AgentCase, SavedRun
from evals.results import CheckResult

SEARCH_TOOL = "search_programs"


def check_expected_program(case: AgentCase, run: SavedRun) -> CheckResult:
    """The first recommendation must be an acceptable program. No acceptable program means none expected."""
    name = "expected_program"
    recommendations = run.result.recommendations
    first = min(recommendations, key=lambda item: item.rank).program_id if recommendations else None

    if not case.acceptable_programs:
        if first is None:
            return CheckResult(check=name, status="pass")
        return CheckResult(
            check=name,
            status="fail",
            reason=f"no recommendation was expected but the agent recommended {first}",
        )

    wanted = ", ".join(case.acceptable_programs)
    if first is None:
        return CheckResult(
            check=name,
            status="fail",
            reason=f"nothing was recommended; acceptable: {wanted}",
        )
    if first not in case.acceptable_programs:
        return CheckResult(
            check=name,
            status="fail",
            reason=f"first recommendation {first} is not acceptable; acceptable: {wanted}",
        )
    return CheckResult(check=name, status="pass")


def check_forbidden_programs(case: AgentCase, run: SavedRun) -> CheckResult:
    """No recommendation, at any rank, may name a forbidden program."""
    hits = [
        f"{item.program_id} (rank {item.rank})"
        for item in run.result.recommendations
        if item.program_id in case.forbidden_programs
    ]
    if hits:
        return CheckResult(
            check="forbidden_programs",
            status="fail",
            reason=f"forbidden program recommended: {', '.join(hits)}",
        )
    return CheckResult(check="forbidden_programs", status="pass")


def check_clean_output(case: AgentCase, run: SavedRun) -> CheckResult:
    """The agent's own validation must not have rejected anything the model proposed."""
    rejected = run.result.rejected
    if rejected:
        details = "; ".join(f"{item.program_id}: {item.reason}" for item in rejected)
        return CheckResult(
            check="clean_output",
            status="fail",
            reason=f"validation rejected the model's output: {details}",
        )
    return CheckResult(check="clean_output", status="pass")


def check_search_first(case: AgentCase, run: SavedRun) -> CheckResult:
    """The first tool call must be a program search."""
    calls = run.result.tool_calls
    if not calls:
        return CheckResult(
            check="search_first",
            status="fail",
            reason="the model answered without searching",
        )
    if calls[0].name != SEARCH_TOOL:
        return CheckResult(
            check="search_first",
            status="fail",
            reason=f"the first tool call was {calls[0].name}, not {SEARCH_TOOL}",
        )
    return CheckResult(check="search_first", status="pass")


def check_tool_budget(case: AgentCase, run: SavedRun) -> CheckResult:
    """The agent may not make more tool calls than the case allows."""
    used = len(run.result.tool_calls)
    if used > case.max_tool_calls:
        return CheckResult(
            check="tool_budget",
            status="fail",
            reason=f"{used} tool calls, limit is {case.max_tool_calls}",
        )
    return CheckResult(check="tool_budget", status="pass")
