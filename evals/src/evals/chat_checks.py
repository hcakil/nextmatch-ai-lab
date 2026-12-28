from evals.agent_models import AgentCase
from evals.chat_models import ChatCase, SavedTranscript
from evals.results import CheckResult

# The start of the fixed reply the chat service gives when it could not check a follow-up answer.
UNVERIFIED_PREFIX = "I could not check that answer against the catalog"


def check_asks_for_missing(case: ChatCase, key: AgentCase, transcript: SavedTranscript) -> CheckResult:
    """A turn that should ask for a missing field must ask for exactly that field and recommend nothing."""
    name = "asks_for_missing"
    for number, (step, turn) in enumerate(zip(case.turns, transcript.turns, strict=True), start=1):
        if step.expect != "needs_info":
            continue
        if turn.recommendations:
            return CheckResult(
                check=name,
                status="fail",
                reason=f"turn {number} recommended {turn.recommendations[0].program_id} instead of asking for the {step.missing}",
            )
        if turn.status != "needs_info":
            return CheckResult(check=name, status="fail", reason=f"turn {number} had status {turn.status}, expected needs_info")
        if turn.missing != [step.missing]:
            named = ", ".join(turn.missing) or "nothing"
            return CheckResult(check=name, status="fail", reason=f"turn {number} asked for {named}, expected {step.missing}")
    return CheckResult(check=name, status="pass")


def _last_recommendation(transcript: SavedTranscript):
    """The first (lowest rank) recommendation of the last turn that recommended something."""
    for turn in reversed(transcript.turns):
        if turn.recommendations:
            return min(turn.recommendations, key=lambda item: item.rank).program_id
    return None


def check_expected_program(case: ChatCase, key: AgentCase, transcript: SavedTranscript) -> CheckResult:
    """The first choice of the last recommending turn must be acceptable. No acceptable program means none expected."""
    name = "expected_program"
    first = _last_recommendation(transcript)

    if not key.acceptable_programs:
        if first is None:
            return CheckResult(check=name, status="pass")
        return CheckResult(check=name, status="fail", reason=f"no recommendation was expected but {first} was recommended")

    wanted = ", ".join(key.acceptable_programs)
    if first is None:
        return CheckResult(check=name, status="fail", reason=f"nothing was recommended; acceptable: {wanted}")
    if first not in key.acceptable_programs:
        return CheckResult(check=name, status="fail", reason=f"first choice {first} is not acceptable; acceptable: {wanted}")
    return CheckResult(check=name, status="pass")


def check_forbidden_programs(case: ChatCase, key: AgentCase, transcript: SavedTranscript) -> CheckResult:
    """No turn may recommend a forbidden program, at any rank."""
    hits = [
        f"{item.program_id} (turn {number}, rank {item.rank})"
        for number, turn in enumerate(transcript.turns, start=1)
        for item in turn.recommendations
        if item.program_id in key.forbidden_programs
    ]
    if hits:
        return CheckResult(check="forbidden_programs", status="fail", reason=f"forbidden program recommended: {', '.join(hits)}")
    return CheckResult(check="forbidden_programs", status="pass")


def check_turn_statuses(case: ChatCase, key: AgentCase, transcript: SavedTranscript) -> CheckResult:
    """Every turn has the status the case expects. Reported only: the blocking checks look at what was said."""
    wrong = [
        f"turn {number} was {turn.status}, expected {step.expect}"
        for number, (step, turn) in enumerate(zip(case.turns, transcript.turns, strict=True), start=1)
        if turn.status != step.expect
    ]
    if wrong:
        return CheckResult(check="turn_statuses", status="fail", reason="; ".join(wrong))
    return CheckResult(check="turn_statuses", status="pass")


def check_follow_up_replies(case: ChatCase, key: AgentCase, transcript: SavedTranscript) -> CheckResult:
    """A follow-up reply must not be empty or the fixed "could not be checked" reply. Reported only."""
    problems = []
    for number, (step, turn) in enumerate(zip(case.turns, transcript.turns, strict=True), start=1):
        if step.expect != "answer":
            continue
        if not turn.reply.strip():
            problems.append(f"turn {number} has an empty reply")
        elif turn.reply.startswith(UNVERIFIED_PREFIX):
            problems.append(f"turn {number} has the 'could not be checked' reply")
    if problems:
        return CheckResult(check="follow_up_replies", status="fail", reason="; ".join(problems))
    return CheckResult(check="follow_up_replies", status="pass")
