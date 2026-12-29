"""The HTTP service: POST /chat and GET /health."""

import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

from agent.catalog import Catalog
from agent.graph import InvalidModelOutputError
from agent.llm import MissingCredentialsError, load_model
from agent.models import Recommendation
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from google.genai import errors as genai_errors
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import AfterValidator, BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from chat.limits import DemoLimitReached, DemoLimits, client_ip
from chat.logs import log_request
from chat.reviewing import ReviewNote
from chat.store import SessionFull, SessionStore
from chat.tracing import Tracer
from chat.turn import run_turn

logger = logging.getLogger("chat")

PAGE_FILE = Path(__file__).parent / "static" / "index.html"
# The two diagrams shown on the page. Same layout in the repository and in the image: <root>/docs/img.
IMAGE_DIR = Path(__file__).resolve().parents[3] / "docs" / "img"
PAGE_IMAGES = ("process-a-agent-run.svg", "process-b-mcp.svg")
# The page loads nothing from outside and talks only to its own origin.
PAGE_CSP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"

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
    review: list[ReviewNote] | None = None  # only with CHAT_REVIEW=1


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


LOGGED_PATHS = ("/chat", "/health")  # any other path is logged as "other": the text is the caller's


def error_response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    request.state.log["outcome"] = code
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def create_app(
    catalog: Catalog,
    model_factory: Callable[[], BaseChatModel] = load_model,
    store: SessionStore | None = None,
    credentials_configured: Callable[[], bool] = model_configured,
    tracer: Tracer | None = None,
    limits: DemoLimits | None = None,
    trusted_proxy_hops: int = 1,
    cors_origins: list[str] | None = None,
    review: bool = False,
) -> FastAPI:
    app = FastAPI(title="Program Fit chat", redoc_url=None)
    if cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    page = PAGE_FILE.read_text(encoding="utf-8")
    store = SessionStore() if store is None else store
    cached: list[BaseChatModel] = []

    def get_model() -> BaseChatModel:
        if not cached:
            cached.append(model_factory())
        return cached[0]

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        log = {"path": request.url.path if request.url.path in LOGGED_PATHS else "other"}
        if log["path"] == "/chat":
            # turn: the turns the session has completed after this request
            log.update(session_id=None, turn=None, tool_calls=[], rejected=0, unverified_ids=[])
        request.state.log = log

        def emit(status_code: int, outcome: str) -> None:
            latency = round((time.perf_counter() - started) * 1000)
            log_request(**{**log, "outcome": log.get("outcome", outcome), "status_code": status_code, "latency_ms": latency})

        try:
            response = await call_next(request)
        except Exception:
            emit(500, "internal_error")
            raise
        emit(response.status_code, "ok")
        return response

    # Handlers are plain functions: FastAPI runs them in a thread pool, and the graph is synchronous.
    @app.post("/chat", response_model=ChatResponse, response_model_exclude_none=True)
    def chat(body: ChatRequest, request: Request) -> ChatResponse:
        log = request.state.log
        log["session_id"] = body.session_id
        if limits:
            peer = request.client.host if request.client else None
            limits.check(client_ip(request.headers.get("x-forwarded-for"), peer, trusted_proxy_hops))
        model = get_model()  # first, so a missing key does not create a session
        entry = store.get(body.session_id)
        log["turn"] = entry.turns
        with entry.lock:
            if entry.turns >= store.max_turns:
                raise SessionFull()
            config = tracer.config(body.session_id) if tracer else None
            try:
                reply = run_turn(entry.session, body.message, model, catalog, config, review)
            finally:
                if tracer:
                    tracer.flush()
            entry.turns += 1
            turn = entry.turns
        log.update(
            turn=turn,
            outcome=reply.status,
            tool_calls=reply.tool_calls,
            rejected=reply.rejected,
            unverified_ids=reply.unverified_ids,
        )
        return ChatResponse(
            session_id=body.session_id,
            reply=reply.reply,
            status=reply.status,
            missing=list(reply.missing),
            recommendations=reply.recommendations,
            tool_calls=reply.tool_calls,
            turn=turn,
            review=reply.review,
        )

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home() -> HTMLResponse:
        return HTMLResponse(page, headers={"Content-Security-Policy": PAGE_CSP})

    @app.get("/img/{name}", include_in_schema=False)
    def image(name: str) -> Response:
        # Only the listed files: no other name, and no path, can reach the file system.
        if name not in PAGE_IMAGES:
            raise StarletteHTTPException(status_code=404)
        path = IMAGE_DIR / name
        if not path.is_file():
            raise StarletteHTTPException(status_code=404)
        return Response(path.read_bytes(), media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok", model_configured=credentials_configured())

    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, error: RequestValidationError):
        # Field names and rule messages only: the input itself is never echoed.
        problems = "; ".join(f"{item['loc'][-1]}: {item['msg']}" for item in error.errors())
        return error_response(request, 422, "validation_error", problems)

    @app.exception_handler(StarletteHTTPException)
    async def on_http(request: Request, error: StarletteHTTPException):
        codes = {404: "not_found", 405: "method_not_allowed"}
        return error_response(request, error.status_code, codes.get(error.status_code, "http_error"), str(error.detail))

    @app.exception_handler(SessionFull)
    async def on_full(request: Request, error: SessionFull):
        return error_response(request, 429, "session_full", "This session has reached its turn limit. Start a new session.")

    @app.exception_handler(DemoLimitReached)
    async def on_demo_limit(request: Request, error: DemoLimitReached):
        who = "You have" if error.scope == "ip" else "The demo has"
        hours = max(1, round(error.retry_after / 3600))
        message = f"Demo limit reached: {who} used all turns allowed for today. The count restarts at midnight UTC (in about {hours} h)."
        response = error_response(request, 429, "demo_limit_reached", message)
        response.headers["Retry-After"] = str(error.retry_after)
        return response

    @app.exception_handler(InvalidModelOutputError)
    async def on_invalid_output(request: Request, error: InvalidModelOutputError):
        logger.error("invalid model output: %s", error)
        return error_response(request, 502, "invalid_model_output", "The model's answer could not be used. Please try again.")

    async def on_unavailable(request: Request, error: Exception):
        logger.error("model unavailable: %s", type(error).__name__)
        return error_response(request, 503, "model_unavailable", "The model is not available right now.")

    for error_type in MODEL_UNAVAILABLE:
        app.add_exception_handler(error_type, on_unavailable)

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, error: Exception):
        logger.error("unhandled error: %s", type(error).__name__, exc_info=error)
        return error_response(request, 500, "internal_error", "Something went wrong.")

    return app
