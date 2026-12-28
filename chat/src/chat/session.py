"""The state of one conversation and the result of one turn."""

from dataclasses import dataclass, field

from agent.models import Recommendation, RecommendationResult

from chat.profile import Profile

NEEDS_INFO = "needs_info"
RECOMMENDATIONS = "recommendations"
ANSWER = "answer"


@dataclass
class Session:
    profile: Profile = field(default_factory=Profile)
    # The profile the last recommendation was made for; None until the first one.
    recommended_for: Profile | None = None
    last_result: RecommendationResult | None = None
    history: list[tuple[str, str]] = field(default_factory=list)  # ("user" | "assistant", text)
    # Program and publication ids the user was shown or a tool returned in this session.
    seen_ids: set[str] = field(default_factory=set)


@dataclass
class TurnReply:
    status: str
    reply: str
    missing: tuple[str, ...] = ()
    recommendations: list[Recommendation] = field(default_factory=list)
    tool_calls: list[str] = field(default_factory=list)
    rejected: int = 0  # recommendations the agent's validation dropped (logged, never shown)
    unverified_ids: list[str] = field(default_factory=list)  # ids that failed the check of a follow-up
    review: list | None = None  # ReviewNote items; None when the review is off or failed
