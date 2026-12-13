from typing import Annotated, TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    RemoveMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from agent.catalog import Catalog
from agent.models import CandidateProfile, ModelAnswer, RecommendationResult, ToolCall
from agent.prompt import FINAL_REQUEST, SYSTEM_PROMPT, describe_candidate
from agent.tools import build_tools
from agent.validation import validate_answer


# The most tool calls a run may execute. It matches the `max_tool_calls` of the eval cases.
MAX_TOOL_CALLS = 6

LIMIT_NOTE = (
    f"The search limit of {MAX_TOOL_CALLS} tool calls was reached, so your last request was not "
    "run. Answer now from the tool results you already have; if none of them fits the "
    "candidate, say that no program fits."
)


class InvalidModelOutputError(RuntimeError):
    """Raised when the model's final answer does not fit the output structure."""


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    answer: ModelAnswer | None


def build_graph(model: BaseChatModel, catalog: Catalog):
    """The tool loop (assistant <-> tools), then one step that asks for the structured answer.

    The model is a parameter, so tests can pass a scripted fake.
    """
    tools = build_tools(catalog)
    model_with_tools = model.bind_tools(tools)

    def assistant(state: AgentState):
        reply = model_with_tools.invoke([SystemMessage(SYSTEM_PROMPT)] + state["messages"])
        return {"messages": [reply]}

    def route_after_assistant(state: AgentState) -> str:
        """tools if the model asked for calls that fit the limit, limit if they would not, else finalize."""
        requested = getattr(state["messages"][-1], "tool_calls", None) or []
        if not requested:
            return "finalize"
        executed = sum(isinstance(message, ToolMessage) for message in state["messages"])
        return "tools" if executed + len(requested) <= MAX_TOOL_CALLS else "limit"

    def limit(state: AgentState):
        """Drop the request that would go past the limit (so it never counts as a tool call) and say why."""
        return {"messages": [RemoveMessage(id=state["messages"][-1].id), HumanMessage(LIMIT_NOTE)]}

    def finalize(state: AgentState):
        structured = model.with_structured_output(ModelAnswer)
        messages = [SystemMessage(SYSTEM_PROMPT)] + state["messages"] + [HumanMessage(FINAL_REQUEST)]
        try:
            answer = structured.invoke(messages)
        except Exception as error:
            raise InvalidModelOutputError(f"The model's answer was invalid: {error}") from error
        if not isinstance(answer, ModelAnswer):
            raise InvalidModelOutputError("The model's answer was invalid: no structured answer.")
        return {"answer": answer}

    builder = StateGraph(AgentState)
    builder.add_node("assistant", assistant)
    builder.add_node("tools", ToolNode(tools))
    builder.add_node("limit", limit)
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges(
        "assistant",
        route_after_assistant,
        {"tools": "tools", "limit": "limit", "finalize": "finalize"},
    )
    builder.add_edge("tools", "assistant")
    builder.add_edge("limit", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()


def run_agent(
    candidate: CandidateProfile,
    catalog: Catalog,
    model: BaseChatModel,
    config: RunnableConfig | None = None,
) -> RecommendationResult:
    """Run the graph, validate the answer in code, and attach the tool trace.

    `config` is passed to the graph unchanged (callbacks for tracing, tags); it never changes the result.
    """
    graph = build_graph(model, catalog)
    state = graph.invoke(
        {"messages": [HumanMessage(describe_candidate(candidate))], "answer": None},
        config=config,
    )
    result = validate_answer(state["answer"], candidate, catalog)

    trace = [
        ToolCall(name=call["name"], args=call["args"])
        for message in state["messages"]
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]
    return result.model_copy(update={"tool_calls": trace})
