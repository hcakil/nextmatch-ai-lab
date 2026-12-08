import pytest
from pydantic import ValidationError

from evals.results import CheckResult


def test_passing_result_needs_no_reason() -> None:
    result = CheckResult(check="grounding", status="pass")

    assert result.passed
    assert result.reason is None


def test_failing_result_keeps_reason() -> None:
    result = CheckResult(check="length", status="fail", reason="300 words, allowed 120-250")

    assert not result.passed
    assert "300 words" in result.reason


def test_failing_result_without_reason_is_rejected() -> None:
    with pytest.raises(ValidationError, match="must include a reason"):
        CheckResult(check="length", status="fail")


def test_unknown_status_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CheckResult(check="length", status="maybe")
