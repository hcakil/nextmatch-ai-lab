from typing import Literal

from pydantic import BaseModel, model_validator


class CheckResult(BaseModel):
    check: str
    status: Literal["pass", "fail"]
    reason: str | None = None

    @model_validator(mode="after")
    def fail_needs_reason(self) -> "CheckResult":
        if self.status == "fail" and not self.reason:
            raise ValueError("a failing result must include a reason")
        return self

    @property
    def passed(self) -> bool:
        return self.status == "pass"
