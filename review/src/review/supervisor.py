"""The supervisor graph: the Program Fit Agent, then the reviewer on each recommendation."""

from typing import TypedDict

from agent.catalog import Catalog
from agent.graph import run_agent
from agent.models import CandidateProfile, RecommendationResult
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from review.models import RecommendationReview
from review.reviewer import review_recommendation


class SupervisedResult(BaseModel):
    """The agent's result unchanged, and a review of each recommendation."""

    result: RecommendationResult
    review: list[RecommendationReview]


class SupervisorState(TypedDict):
    candidate: CandidateProfile
    result: RecommendationResult | None
    review: list[RecommendationReview] | None


def next_worker(state: SupervisorState) -> str:
    """Routing is code: each worker runs once, and the reviewer only when there is something to review."""
    if state["result"] is None:
        return "recommender"
    if state["result"].recommendations and state["review"] is None:
        return "reviewer"
    return END


def build_supervisor(model: BaseChatModel, catalog: Catalog):
    def supervisor(state: SupervisorState):
        return {}  # no state change: the decision is the conditional edge below

    def recommender(state: SupervisorState, config: RunnableConfig):
        return {"result": run_agent(state["candidate"], catalog, model, config)}

    def reviewer(state: SupervisorState, config: RunnableConfig):
        reviews = [
            review_recommendation(item, state["candidate"], catalog, model, config)
            for item in state["result"].recommendations
        ]
        return {"review": reviews}

    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("recommender", recommender)
    builder.add_node("reviewer", reviewer)
    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges("supervisor", next_worker, {"recommender": "recommender", "reviewer": "reviewer", END: END})
    builder.add_edge("recommender", "supervisor")
    builder.add_edge("reviewer", "supervisor")
    return builder.compile()


def run_supervised(
    candidate: CandidateProfile, catalog: Catalog, model: BaseChatModel, config: RunnableConfig | None = None
) -> SupervisedResult:
    state = build_supervisor(model, catalog).invoke(
        {"candidate": candidate, "result": None, "review": None}, config=config
    )
    return SupervisedResult(result=state["result"], review=state["review"] or [])
