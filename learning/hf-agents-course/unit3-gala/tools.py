"""Auxiliary tools for Alfred's gala agent, from the HF Agents Course, Unit 3.

Follows the LangChain tab of the course page "Building and Integrating Tools
for Your Agent". Tools are added step by step.
"""

import random

from huggingface_hub import list_models
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import Tool

# Web search: lets Alfred look up news and general knowledge
search_tool = DuckDuckGoSearchRun()


# Weather: a dummy tool, as in the course (no real weather API)
def get_weather_info(location: str) -> str:
    """Fetches dummy weather information for a given location."""
    # Dummy weather data
    weather_conditions = [
        {"condition": "Rainy", "temp_c": 15},
        {"condition": "Clear", "temp_c": 25},
        {"condition": "Windy", "temp_c": 20},
    ]
    # Randomly select a weather condition
    data = random.choice(weather_conditions)
    return f"Weather in {location}: {data['condition']}, {data['temp_c']}°C"


weather_info_tool = Tool(
    name="get_weather_info",
    func=get_weather_info,
    description="Fetches dummy weather information for a given location.",
)


# Hub stats: most downloaded model of an author on the Hugging Face Hub
def get_hub_stats(author: str) -> str:
    """Fetches the most downloaded model from a specific author on the Hugging Face Hub."""
    try:
        # List models from the specified author, sorted by downloads
        models = list(list_models(author=author, sort="downloads",  limit=1))

        if models:
            model = models[0]
            return f"The most downloaded model by {author} is {model.id} with {model.downloads:,} downloads."
        else:
            return f"No models found for author {author}."
    except Exception as e:
        return f"Error fetching models for {author}: {str(e)}"


hub_stats_tool = Tool(
    name="get_hub_stats",
    func=get_hub_stats,
    description="Fetches the most downloaded model from a specific author on the Hugging Face Hub.",
)


if __name__ == "__main__":
    # No LLM here: only check that the tools work.
    #print(search_tool.invoke("Who's the current President of France?"))
   # print(get_weather_info("Paris"))
    print(hub_stats_tool.invoke("facebook"))
