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

load_dotenv()

# Generate the chat interface, including the tools
chat = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_MODEL"],
    google_api_key=os.environ["GEMINI_API_KEY"],
)
tools = [guest_info_tool]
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


if __name__ == "__main__":
    messages = [HumanMessage(content="Tell me about our guest named 'Lady Ada Lovelace'.")]
    response = alfred.invoke({"messages": messages})

    # Show every step, so the tool call is visible
    for m in response["messages"]:
        m.pretty_print()

    print("🎩 Alfred's Response:")
    print(response["messages"][-1].text)
