"""A scripted chat model for tests: no network, no key, fixed replies.

One model serves both steps of a chat turn. Reading a message into a profile update takes the
next item of `updates` (one per turn); the agent's own run uses `replies` and `final_answer`.
"""

from typing import Any

from chat.profile import ProfileUpdate
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from review.models import ReviewDraft


class ScriptedChatModel(BaseChatModel):
    updates: list[Any] = []  # ProfileUpdate, or an Exception to raise
    replies: list[AIMessage] = [AIMessage(content="done")]
    final_answer: Any = None
    position: int = 0
    update_position: int = 0
    agent_runs: int = 0  # how many times the agent asked for its structured answer
    drafts: list[Any] = []  # ReviewDraft, or an Exception to raise, one per reviewed recommendation
    draft_position: int = 0
    seen: list[Any] = []  # the messages of every plain model call (the agent's tool loop)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.seen.append(messages)
        reply = self.replies[self.position]
        self.position += 1
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        if schema is ProfileUpdate:

            def read(_messages):
                item = self.updates[self.update_position]
                self.update_position += 1
                if isinstance(item, Exception):
                    raise item
                return item

            return RunnableLambda(read)

        if schema is ReviewDraft:

            def review(_messages):
                item = self.drafts[self.draft_position]
                self.draft_position += 1
                if isinstance(item, Exception):
                    raise item
                return item

            return RunnableLambda(review)

        def produce(_messages):
            self.position = 0
            self.agent_runs += 1
            if isinstance(self.final_answer, Exception):
                raise self.final_answer
            return self.final_answer

        return RunnableLambda(produce)
