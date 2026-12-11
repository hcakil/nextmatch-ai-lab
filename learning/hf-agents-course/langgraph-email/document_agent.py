"""Alfred's document analysis graph from the HF Agents Course, Unit 2.3 (LangGraph).

Follows the course code. Differences from the course:
- Gemini (langchain-google-genai) instead of OpenAI (langchain_openai).
- A plain Python file with `uv` instead of a Colab notebook, so there is no
  `%pip install`, no `IPython.display`, and the API key comes from `learning/.env`.

Imports are added step by step, as each part of the course needs them.
"""

import base64
import os
from pathlib import Path
from typing import Annotated, Optional, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()


# Defining the agent's state
class AgentState(TypedDict):
    # The document provided
    input_file: Optional[str]  # Contains file path (PDF/PNG)

    # `add_messages` is a reducer: a node returns only the new message and
    # LangGraph appends it to the list instead of overwriting the list.
    messages: Annotated[list[AnyMessage], add_messages]


# Preparing tools
# The course uses ChatOpenAI(model="gpt-4o") for both models; we use Gemini,
# which accepts images too. Both read the model name from learning/.env.
vision_llm = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_MODEL"],
    google_api_key=os.environ["GEMINI_API_KEY"],
)


def extract_text(img_path: str) -> str:
    """
    Extract text from an image file using a multimodal model.

    Master Wayne often leaves notes with his training regimen or meal plans.
    This allows me to properly analyze the contents.
    """
    all_text = ""
    try:
        # Read image and encode as base64
        with open(img_path, "rb") as image_file:
            image_bytes = image_file.read()

        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        # Prepare the prompt including the base64 image data
        message = [
            HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": (
                            "Extract all the text from this image. "
                            "Return only the extracted text, no explanations."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{image_base64}"},
                    },
                ]
            )
        ]

        # Call the vision-capable model
        response = vision_llm.invoke(message)

        # Append extracted text. Gemini's `content` can be a list of blocks;
        # `.text` is the plain string.
        all_text += response.text + "\n\n"

        return all_text.strip()
    except Exception as e:
        # A butler should handle errors gracefully
        error_msg = f"Error extracting text: {str(e)}"
        print(error_msg)
        return ""


def divide(a: int, b: int) -> float:
    """Divide a and b - for Master Wayne's occasional calculations."""
    return a / b


# Equip the butler with tools
tools = [divide, extract_text]

llm = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_MODEL"],
    google_api_key=os.environ["GEMINI_API_KEY"],
)
# The course passes parallel_tool_calls=False, an OpenAI-only option: Gemini
# rejects it ("Extra inputs are not permitted"), so it is left out here.
llm_with_tools = llm.bind_tools(tools)


# The nodes
def assistant(state: AgentState):
    # System message
    textual_description_of_tool = """
extract_text(img_path: str) -> str:
    Extract text from an image file using a multimodal model.

    Args:
        img_path: A local image file path (strings).

    Returns:
        A single string containing the concatenated text extracted from each image.
divide(a: int, b: int) -> float:
    Divide a and b
"""
    image = state["input_file"]
    sys_msg = SystemMessage(
        content=(
            "You are a helpful butler named Alfred that serves Mr. Wayne and Batman. "
            "You can analyse documents and run computations with provided tools:\n"
            f"{textual_description_of_tool} \n"
            f"You have access to some optional images. Currently the loaded image is: {image}"
        )
    )

    return {
        "messages": [llm_with_tools.invoke([sys_msg] + state["messages"])],
        "input_file": state["input_file"],
    }


# The graph (ReAct pattern: Reason -> Act -> Observe, repeated until done)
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
react_graph = builder.compile()


if __name__ == "__main__":
    # The course shows the graph with display(Image(...draw_mermaid_png())) in a
    # notebook. In a script we print Mermaid text; paste it into mermaid.live.
    print(react_graph.get_graph(xray=True).draw_mermaid())

    # Example 1: Simple calculations
    messages = [HumanMessage(content="Divide 6790 by 5")]
    messages = react_graph.invoke({"messages": messages, "input_file": None})

    # Show the messages
    for m in messages["messages"]:
        m.pretty_print()

    # Example 2: Analyzing Master Wayne's training documents.
    # The path is built from this file's folder so it works from any cwd.
    image_path = str(Path(__file__).parent / "Batman_training_and_meals.png")
    messages = [
        HumanMessage(
            content=(
                "According to the note provided by Mr. Wayne in the provided images. "
                "What's the list of items I should buy for the dinner menu?"
            )
        )
    ]
    messages = react_graph.invoke({"messages": messages, "input_file": image_path})

    for m in messages["messages"]:
        m.pretty_print()
