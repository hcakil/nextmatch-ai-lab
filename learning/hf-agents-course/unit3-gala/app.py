"""Alfred, the gala agent, from the HF Agents Course, Unit 3 (LangGraph tab).

Follows the course page "Creating a RAG Tool for Guest Stories", Step 3.
Differences from the course:
- Gemini (langchain-google-genai) instead of HuggingFaceEndpoint/ChatHuggingFace;
  the API key and model name come from `learning/.env`, as in `document_agent.py`.
- The final answer is printed with `.text`, because Gemini's `content` can be a
  list of blocks.

Run from the `learning/` folder: python hf-agents-course/unit3-gala/app.py
"""

import os
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AnyMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from retriever import guest_info_tool
from tools import hub_stats_tool, search_tool, weather_info_tool

load_dotenv()

# Generate the chat interface, including the tools
chat = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_MODEL"],
    google_api_key=os.environ["GEMINI_API_KEY"],
)
tools = [guest_info_tool, search_tool, weather_info_tool, hub_stats_tool]
chat_with_tools = chat.bind_tools(tools)


# Generate the AgentState and Agent graph
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def assistant(state: AgentState):
    return {
        "messages": [chat_with_tools.invoke(state["messages"])],
    }


# The graph
builder = StateGraph(AgentState)

# Define nodes: these do the work
builder.add_node("assistant", assistant)
builder.add_node("tools", ToolNode(tools))

# Define edges: these determine how the control flow moves
builder.add_edge(START, "assistant")
builder.add_conditional_edges(
    "assistant",
    # If the latest message requires a tool, route to tools
    # Otherwise, provide a direct response
    tools_condition,
)
builder.add_edge("tools", "assistant")
alfred = builder.compile()


QUESTIONS = [
    # Needs guest_info_retriever
    "Tell me about our guest named 'Lady Ada Lovelace'.",
    # The course's final example: needs get_hub_stats (and maybe web search)
    "Who is Facebook and what's their most popular model?",
    # Needs get_weather_info
    "What's the weather like in Paris tonight? Will it be suitable for our fireworks display?",
    # Course Example 3: get_hub_stats for another author
    "One of our guests is from Qwen. What can you tell me about their most popular model?",
    # Course Example 4: several tools (guest info and web search)
    "I need to speak with Dr. Nikola Tesla about recent advancements in wireless energy. "
    "Can you help me prepare for this conversation?",
]


def show(response):
    # Show every step, so the tool calls are visible
    for m in response["messages"]:
        m.pretty_print()

    print("🎩 Alfred's Response:")
    print(response["messages"][-1].text)


if __name__ == "__main__":
    for question in QUESTIONS:
        print(f"\n===== {question}")
        show(alfred.invoke({"messages": [HumanMessage(content=question)]}))

    # Conversation memory: the graph itself keeps no memory between `invoke`
    # calls. As in the course, we pass the earlier messages back in with the
    # next question. (A checkpointer such as `MemorySaver` is the alternative.)
    print("\n===== Memory: two questions in a row")
    response = alfred.invoke(
        {
            "messages": [
                HumanMessage(
                    content="Tell me about 'Lady Ada Lovelace'. "
                    "What's her background and how is she related to me?"
                )
            ]
        }
    )
    show(response)

    # "she" only makes sense because the first exchange is passed along
    response = alfred.invoke(
        {
            "messages": response["messages"]
            + [HumanMessage(content="What projects is she currently working on?")]
        }
    )
    show(response)
