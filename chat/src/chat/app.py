"""The HTTP service: POST /chat and GET /health."""

import logging
from collections.abc import Callable
from typing import Annotated

from agent.catalog import Catalog
from agent.graph import InvalidModelOutputError
from agent.llm import MissingCredentialsError, load_model
from agent.models import Recommendation
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from google.genai import errors as genai_errors
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import AfterValidator, BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from chat.store import SessionFull, SessionStore
from chat.turn import run_turn

logger = logging.getLogger("chat")

# A missing key, or a model service that cannot be reached or refuses the request.
MODEL_UNAVAILABLE = (MissingCredentialsError, ConnectionError, TimeoutError, genai_errors.APIError)


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be only spaces")
    return value


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    message: Annotated[str, Field(min_length=1, max_length=2000), AfterValidator(_not_blank)]


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    status: str
    missing: list[str]
    recommendations: list[Recommendation]
    tool_calls: list[str]
    turn: int


class HealthResponse(BaseModel):
    status: str
    model_configured: bool


def model_configured() -> bool:
    """True when the Gemini key is set. Builds the model object, which makes no request."""
    try:
        load_model()
    except MissingCredentialsError:
        return False
    return True


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def create_app(
    catalog: Catalog,
    model_factory: Callable[[], BaseChatModel] = load_model,
    store: SessionStore | None = None,
    credentials_configured: Callable[[], bool] = model_configured,
) -> FastAPI:
    app = FastAPI(title="Program Fit chat", docs_url=None, redoc_url=None)
    store = SessionStore() if store is None else store
    cached: list[BaseChatModel] = []

    def get_model() -> BaseChatModel:
        if not cached:
            cached.append(model_factory())
        return cached[0]

    # Handlers are plain functions: FastAPI runs them in a thread pool, and the graph is synchronous.
    @app.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        model = get_model()  # first, so a missing key does not create a session
        entry = store.get(request.session_id)
        with entry.lock:
            if entry.turns >= store.max_turns:
                raise SessionFull()
            reply = run_turn(entry.session, request.message, model, catalog)
            entry.turns += 1
            turn = entry.turns
        return ChatResponse(
            session_id=request.session_id,
            reply=reply.reply,
            status=reply.status,
            missing=list(reply.missing),
            recommendations=reply.recommendations,
            tool_calls=reply.tool_calls,
            turn=turn,
        )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok", model_configured=credentials_configured())

    @app.exception_handler(RequestValidationError)
    async def on_validation(_: Request, error: RequestValidationError):
        # Field names and rule messages only: the input itself is never echoed.
        problems = "; ".join(f"{item['loc'][-1]}: {item['msg']}" for item in error.errors())
        return error_response(422, "validation_error", problems)

    @app.exception_handler(StarletteHTTPException)
    async def on_http(_: Request, error: StarletteHTTPException):
        codes = {404: "not_found", 405: "method_not_allowed"}
        return error_response(error.status_code, codes.get(error.status_code, "http_error"), str(error.detail))

    @app.exception_handler(SessionFull)
    async def on_full(_: Request, error: SessionFull):
        return error_response(429, "session_full", "This session has reached its turn limit. Start a new session.")

    @app.exception_handler(InvalidModelOutputError)
    async def on_invalid_output(_: Request, error: InvalidModelOutputError):
        logger.error("invalid model output: %s", error)
        return error_response(502, "invalid_model_output", "The model's answer could not be used. Please try again.")

    async def on_unavailable(_: Request, error: Exception):
        logger.error("model unavailable: %s", type(error).__name__)
        return error_response(503, "model_unavailable", "The model is not available right now.")

    for error_type in MODEL_UNAVAILABLE:
        app.add_exception_handler(error_type, on_unavailable)

    @app.exception_handler(Exception)
    async def on_unexpected(_: Request, error: Exception):
        logger.error("unhandled error: %s", type(error).__name__, exc_info=error)
        return error_response(500, "internal_error", "Something went wrong.")

    return app
