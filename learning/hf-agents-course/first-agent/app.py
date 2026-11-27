import datetime
import importlib.resources
import os

import pytz
import yaml
from dotenv import load_dotenv
from smolagents import CodeAgent, DuckDuckGoSearchTool, LiteLLMModel, VisitWebpageTool, tool

from Gradio_UI import GradioUI
from tools.final_answer import FinalAnswerTool

# find_dotenv() walks up from this file, so a single learning/.env is enough.
load_dotenv()


# Below is an example of a tool that does nothing. Amaze us with your creativity !
@tool
def my_custom_tool(arg1: str, arg2: int) -> str:  # it's important to specify the return type
    # Keep this format for the description / args / args description but feel free to modify the tool
    """A tool that does nothing yet
    Args:
        arg1: the first argument
        arg2: the second argument
    """
    return "What magic will you build ?"


@tool
def get_current_time_in_timezone(timezone: str) -> str:
    """A tool that fetches the current local time in a specified timezone.
    Args:
        timezone: A string representing a valid timezone (e.g., 'America/New_York').
    """
    try:
        # Create timezone object
        tz = pytz.timezone(timezone)
        # Get current time in that timezone
        local_time = datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")
        return f"The current local time in {timezone} is: {local_time}"
    except Exception as e:
        return f"Error fetching time for timezone '{timezone}': {str(e)}"


final_answer = FinalAnswerTool()

# The course template uses a paid Hugging Face Inference model. We call Gemini
# through LiteLLM instead. Both values come from .env (see .env.example).
api_key = os.environ.get("GEMINI_API_KEY")
model_name = os.environ.get("GEMINI_MODEL")
if not api_key or not model_name:
    raise SystemExit("Set GEMINI_API_KEY and GEMINI_MODEL in .env (see .env.example).")

model = LiteLLMModel(
    model_id=f"gemini/{model_name}",
    api_key=api_key,
    max_tokens=2096,
    temperature=0.5,
)

with open("prompts.yaml", "r") as stream:
    prompt_templates = yaml.safe_load(stream)

# The template's prompts.yaml predates smolagents 1.2x, which requires a
# `final_answer` template. Fill any missing keys from the library defaults.
default_templates = yaml.safe_load(
    importlib.resources.files("smolagents.prompts").joinpath("code_agent.yaml").read_text()
)
for key, value in default_templates.items():
    prompt_templates.setdefault(key, value)

agent = CodeAgent(
    model=model,
    # Built-in smolagents web tools: no API key needed. Don't remove final_answer.
    tools=[final_answer, get_current_time_in_timezone, DuckDuckGoSearchTool(), VisitWebpageTool()],
    max_steps=6,
    verbosity_level=1,
    planning_interval=None,
    name=None,
    description=None,
    prompt_templates=prompt_templates,
)


GradioUI(agent).launch()
