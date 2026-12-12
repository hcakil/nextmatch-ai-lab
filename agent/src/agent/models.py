from pydantic import BaseModel, Field, model_validator


class Program(BaseModel):
    id: str = Field(min_length=1)
    institution: str = Field(min_length=1)
    specialty: str = Field(min_length=1)
    visa_types: list[str]  # may be empty: the program sponsors no visa
    tier: int = Field(ge=1, le=3)  # 1 = most competitive
    city: str = Field(min_length=1)
    state: str = Field(min_length=1)
    research_areas: str = Field(min_length=1)


class Publication(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    authors: list[str] = Field(min_length=1)
    year: int
    abstract: str = Field(min_length=1)
    program_id: str = Field(min_length=1)


class CandidateProfile(BaseModel):
    """The input of the agent. All three required fields must be present before any model call."""

    target_specialty: str = Field(min_length=1)
    research_summary: str = Field(min_length=1)
    # The key is required; null means the candidate needs no visa sponsorship.
    visa_need: str | None
    preferred_state: str | None = None


class RecommendationDraft(BaseModel):
    """One recommendation as the model returns it. Rank is assigned by code from the order."""

    program_id: str = Field(min_length=1)
    rationale: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1)


class ModelAnswer(BaseModel):
    """The structured final answer asked from the model."""

    recommendations: list[RecommendationDraft]
    no_match_reason: str | None = None


class Recommendation(BaseModel):
    program_id: str = Field(min_length=1)
    rank: int = Field(ge=1)
    rationale: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1)


class RejectedRecommendation(BaseModel):
    program_id: str
    reason: str


class ToolCall(BaseModel):
    name: str
    args: dict


class RecommendationResult(BaseModel):
    """The output of the agent: validated, ranked, and traceable."""

    recommendations: list[Recommendation]
    rejected: list[RejectedRecommendation] = []
    # Why the list is empty (only set when there are no recommendations).
    reason: str | None = None
    tool_calls: list[ToolCall] = []

    @model_validator(mode="after")
    def check_ranks(self) -> "RecommendationResult":
        ranks = [item.rank for item in self.recommendations]
        if ranks != list(range(1, len(ranks) + 1)):
            raise ValueError("ranks must start at 1 and have no gaps or duplicates")
        return self
