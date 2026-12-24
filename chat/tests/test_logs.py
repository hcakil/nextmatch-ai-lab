import io
import json
import subprocess
import sys

import pytest
from agent.llm import MissingCredentialsError
from chat import tracing
from chat.app import create_app
from chat.logs import request_logger, setup_logging
from chat.profile import ProfileUpdate
from chat.store import SessionStore
from chat.tracing import MissingTracingCredentialsError, Tracer, build_tracer
from fastapi.testclient import TestClient

from .fakes import ScriptedChatModel
from .test_app import ANSWER_PRG1, ID, INTERNAL_J1, make, post

SECRET_WORDS = "zanzibar-quokka-7731"


@pytest.fixture
def lines():
    """The request log lines, as parsed JSON, written to a buffer."""
    stream = io.StringIO()
    handler = setup_logging(stream)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    request_logger.removeHandler(handler)
    request_logger.propagate = True


def test_a_turn_writes_one_json_line_with_the_fields(catalog, lines):
    model = ScriptedChatModel(updates=[INTERNAL_J1], final_answer=ANSWER_PRG1)
    client, _, _ = make(catalog, model)
    post(client, "Internal medicine, J-1.")
    (line,) = lines()
    assert line["event"] == "request"
    assert line["path"] == "/chat"
    assert line["session_id"] == ID
    assert line["turn"] == 1
    assert line["outcome"] == "recommendations"
    assert line["status_code"] == 200
    assert isinstance(line["latency_ms"], int) and line["latency_ms"] >= 0
    assert line["tool_calls"] == []
    assert line["rejected"] == 0
    assert line["unverified_ids"] == []


def test_the_line_has_the_tool_names_and_the_rejected_count(catalog, lines):
    from agent.models import ModelAnswer, RecommendationDraft
    from langchain_core.messages import AIMessage

    answer = ModelAnswer(
        recommendations=[
            RecommendationDraft(program_id="PRG-999", rationale="x", source_ids=["SYN-1001"]),
            RecommendationDraft(program_id="PRG-001", rationale="x", source_ids=["SYN-1001"]),
        ]
    )
    call = AIMessage(content="", tool_calls=[{"name": "search_programs", "args": {"query": "heart"}, "id": "c1"}])
    model = ScriptedChatModel(updates=[INTERNAL_J1], replies=[call, AIMessage(content="done")], final_answer=answer)
    client, _, _ = make(catalog, model)
    post(client, "Internal medicine, J-1.")
    (line,) = lines()
    assert line["tool_calls"] == ["search_programs"]
    assert line["rejected"] == 1


def test_a_failed_follow_up_check_is_in_the_line(catalog, lines):
    from langchain_core.messages import AIMessage

    model = ScriptedChatModel(
        updates=[INTERNAL_J1, ProfileUpdate()],
        final_answer=ANSWER_PRG1,
        replies=[AIMessage(content="done")],
    )
    client, _, _ = make(catalog, model)
    post(client, "Internal medicine, J-1.")
    model.replies = [AIMessage(content="Try PRG-999.")]
    post(client, "More?")
    first, second = lines()
    assert second["outcome"] == "answer"
    assert second["unverified_ids"] == ["PRG-999"]


def test_no_message_text_reaches_the_log(catalog, lines):
    model = ScriptedChatModel(updates=[ProfileUpdate(research_summary=SECRET_WORDS)])
    client, _, _ = make(catalog, model)
    post(client, f"About me: {SECRET_WORDS}")
    text = json.dumps(lines())
    assert SECRET_WORDS not in text
    assert "visa" not in text.lower()  # the reply text (the question about a visa) is not logged either


@pytest.mark.parametrize(
    ("make_client", "code", "status"),
    [
        ("validation", "validation_error", 422),
        ("full", "session_full", 429),
        ("nokey", "model_unavailable", 503),
        ("badoutput", "invalid_model_output", 502),
        ("crash", "internal_error", 500),
    ],
)
def test_an_error_line_carries_the_error_code(catalog, lines, make_client, code, status):
    if make_client == "validation":
        client, _, _ = make(catalog)
        client.post("/chat", json={"session_id": "x", "message": ""})
    elif make_client == "full":
        client, _, _ = make(catalog, ScriptedChatModel(updates=[ProfileUpdate()]), SessionStore(max_turns=1))
        post(client)
        post(client)
    elif make_client == "nokey":

        def no_key():
            raise MissingCredentialsError("GEMINI_API_KEY is not set.")

        client, _, _ = make(catalog, factory=no_key)
        post(client)
    elif make_client == "badoutput":
        client, _, _ = make(catalog, ScriptedChatModel(updates=[ValueError("bad")]))
        post(client)
    else:
        client, _, _ = make(catalog, ScriptedChatModel(updates=[RuntimeError(f"{SECRET_WORDS} /Users/x")]))
        post(client)
    line = lines()[-1]
    assert (line["outcome"], line["status_code"]) == (code, status)
    assert line["latency_ms"] >= 0
    assert SECRET_WORDS not in json.dumps(line)


def test_a_failure_after_the_session_is_known_keeps_the_session_id(catalog, lines):
    client, _, _ = make(catalog, ScriptedChatModel(updates=[ValueError("bad")]))
    post(client)
    (line,) = lines()
    assert line["session_id"] == ID
    assert line["turn"] == 0  # no turn was completed


def test_health_and_other_paths_write_a_line_without_chat_fields(catalog, lines):
    client, _, _ = make(catalog)
    client.get("/health")
    client.get(f"/{SECRET_WORDS}")
    health, other = lines()
    assert health["path"] == "/health" and health["outcome"] == "ok"
    assert other["path"] == "other" and other["outcome"] == "not_found"
    assert "session_id" not in health
    assert SECRET_WORDS not in json.dumps(lines())


def test_each_request_is_one_line(catalog, lines):
    model = ScriptedChatModel(updates=[ProfileUpdate(), ProfileUpdate()])
    client, _, _ = make(catalog, model)
    post(client)
    post(client)
    client.get("/health")
    assert len(lines()) == 3


# --- tracing


class FakeTracer(Tracer):
    def __init__(self):
        self.sessions = []
        self.flushed = 0

    def config(self, session_id):
        self.sessions.append(session_id)
        return {"metadata": {"langfuse_session_id": session_id}}

    def flush(self):
        self.flushed += 1


def test_a_traced_turn_gets_a_config_with_the_session_id_and_is_flushed(catalog, monkeypatch):
    seen = []
    from chat import turn as turn_module

    real = turn_module.run_agent

    def spy(candidate, catalog_, model, config=None):
        seen.append(config)
        return real(candidate, catalog_, model, config)

    monkeypatch.setattr(turn_module, "run_agent", spy)
    tracer = FakeTracer()
    model = ScriptedChatModel(updates=[INTERNAL_J1], final_answer=ANSWER_PRG1)
    app = create_app(catalog, model_factory=lambda: model, credentials_configured=lambda: True, tracer=tracer)
    TestClient(app).post("/chat", json={"session_id": ID, "message": "Internal medicine, J-1."})
    assert tracer.sessions == [ID]
    assert seen == [{"metadata": {"langfuse_session_id": ID}}]
    assert tracer.flushed == 1


def test_a_failed_traced_turn_is_still_flushed(catalog):
    tracer = FakeTracer()
    model = ScriptedChatModel(updates=[ValueError("bad")])
    app = create_app(catalog, model_factory=lambda: model, credentials_configured=lambda: True, tracer=tracer)
    TestClient(app, raise_server_exceptions=False).post("/chat", json={"session_id": ID, "message": "hello there"})
    assert tracer.flushed == 1


def test_the_real_config_names_the_langfuse_session(monkeypatch):
    monkeypatch.setattr(tracing.tracing, "create_handler", lambda: "handler")
    config = Tracer().config("session-0001")
    assert config["callbacks"] == ["handler"]
    assert config["metadata"]["langfuse_session_id"] == "session-0001"


@pytest.mark.parametrize("env", [{}, {"CHAT_TRACE": "0"}, {"CHAT_TRACE": ""}])
def test_tracing_off_reads_no_credential(monkeypatch, env):
    def forbidden():
        raise AssertionError("the credentials must not be read")

    monkeypatch.setattr(tracing, "check_credentials", forbidden)
    assert build_tracer(env) is None


def test_tracing_on_without_credentials_fails_early_and_names_only_the_variables(monkeypatch):
    def missing():
        raise MissingTracingCredentialsError("--trace needs LANGFUSE_PUBLIC_KEY.")

    monkeypatch.setattr(tracing, "check_credentials", missing)
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    with pytest.raises(MissingTracingCredentialsError) as error:
        build_tracer({"CHAT_TRACE": "1"})
    assert "CHAT_TRACE=1 needs LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY" in str(error.value)


def test_tracing_on_with_credentials_gives_a_tracer(monkeypatch):
    monkeypatch.setattr(tracing, "check_credentials", lambda: None)
    assert isinstance(build_tracer({"CHAT_TRACE": "1"}), Tracer)


def test_the_service_without_tracing_never_loads_langfuse():
    code = (
        "import sys; import chat.app, chat.__main__, chat.tracing, chat.logs; "
        "from chat.tracing import build_tracer; assert build_tracer({}) is None; "
        "assert 'langfuse' not in sys.modules"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
