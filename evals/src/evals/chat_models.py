from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ChatTurn(BaseModel):
    message: str = Field(min_length=1)
    expect: Literal["needs_info", "recommendations", "answer"]
    missing: Literal["specialty", "visa"] | None = None

    @model_validator(mode="after")
    def check_missing(self) -> "ChatTurn":
        if self.expect == "needs_info" and self.missing is None:
            raise ValueError("a needs_info turn must name the missing field")
        if self.expect != "needs_info" and self.missing is not None:
            raise ValueError("only a needs_info turn names a missing field")
        return self


class ChatCase(BaseModel):
    """A scripted conversation. `answer_key` is the id of a case in agent_cases.jsonl: its acceptable
    and forbidden programs apply to the recommendations of the conversation."""

    id: str = Field(min_length=1)
    answer_key: str = Field(min_length=1)
    turns: list[ChatTurn] = Field(min_length=1)


# The saved transcript models read only the fields the checks need. Unknown fields are ignored,
# so the chat service can add a field without breaking scoring.


class SavedChatRecommendation(BaseModel):
    program_id: str = Field(min_length=1)
    rank: int = Field(ge=1)


class SavedChatTurn(BaseModel):
    user: str
    status: str
    missing: list[str]
    recommendations: list[SavedChatRecommendation]
    reply: str


class SavedTranscript(BaseModel):
    """One scripted conversation as saved by `python -m chat.run_cases`."""

    case_id: str = Field(min_length=1)
    model: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    turns: list[SavedChatTurn] = Field(min_length=1)
