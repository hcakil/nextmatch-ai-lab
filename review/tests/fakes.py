"""A scripted model for the reviewer and the supervisor: no network, no key."""

from typing import Any

from agent.models import ModelAnswer
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from review.models import ReviewDraft


class ScriptedModel(BaseChatModel):
    """Answers the agent's tool loop with no tool call, then returns a scripted answer per structured schema."""

    answer: Any = None  # a ModelAnswer for the agent
    drafts: list[Any] = []  # ReviewDraft objects (or exceptions), one per review call
    review_calls: int = 0

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content="ok"))])

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        if schema is ModelAnswer:
            return RunnableLambda(lambda _messages: self.answer)
        assert schema is ReviewDraft

        def produce(_messages):
            draft = self.drafts[self.review_calls]
            self.review_calls += 1
            if isinstance(draft, Exception):
                raise draft
            return draft

        return RunnableLambda(produce)
