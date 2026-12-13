from pydantic import BaseModel, Field, model_validator


class AgentCase(BaseModel):
    """What a correct answer looks like for one synthetic candidate.

    `id` is the candidate file name without the extension (for example "cand-001").
    An empty `acceptable_programs` list means that making no recommendation is correct.
    """

    id: str = Field(min_length=1)
    acceptable_programs: list[str]
    forbidden_programs: list[str]
    max_tool_calls: int = Field(ge=1)
    note: str = ""  # why the answer is what it is; read by people, not by the checks

    @model_validator(mode="after")
    def lists_must_not_overlap(self) -> "AgentCase":
        both = sorted(set(self.acceptable_programs) & set(self.forbidden_programs))
        if both:
            raise ValueError(
                f"case '{self.id}': program '{both[0]}' is both acceptable and forbidden"
            )
        return self


# The saved run models read only the fields the checks need. Unknown fields are
# ignored (the pydantic default), so the agent can add a field without breaking
# scoring; removing a needed field fails with a field-named error.


class SavedRecommendation(BaseModel):
    program_id: str = Field(min_length=1)
    rank: int = Field(ge=1)
    rationale: str
    source_ids: list[str]


class SavedRejection(BaseModel):
    program_id: str
    reason: str


class SavedToolCall(BaseModel):
    name: str = Field(min_length=1)
    args: dict


class SavedResult(BaseModel):
    recommendations: list[SavedRecommendation]
    rejected: list[SavedRejection]
    reason: str | None
    tool_calls: list[SavedToolCall]


class SavedRun(BaseModel):
    """One agent run on one candidate, as written by `python -m agent --save`."""

    candidate_id: str = Field(min_length=1)
    model: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    result: SavedResult
