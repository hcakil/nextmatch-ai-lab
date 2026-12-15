"""A scripted chat model for tests: no network, no key, fixed replies."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda


def tool_call_message(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


class ScriptedChatModel(BaseChatModel):
    """Returns `replies` in order for the tool loop, then `final_answer` for the structured step.

    The replies are reused for every run: the position goes back to 0 when a run ends,
    so one model can serve several candidates.
    """

    replies: list[AIMessage]
    final_answer: Any = None
    position: int = 0

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        reply = self.replies[self.position]
        self.position += 1
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        answer = self.final_answer

        def produce(_messages):
            self.position = 0
            if isinstance(answer, Exception):
                raise answer
            return answer

        return RunnableLambda(produce)
