import re
import subprocess
import sys
import threading
import time

import pytest
from agent.graph import InvalidModelOutputError  # noqa: F401  (documents what 502 stands for)
from agent.llm import MissingCredentialsError
from agent.models import ModelAnswer, RecommendationDraft
from chat.app import create_app
from chat.profile import ProfileUpdate
from chat.store import SessionStore
from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from .fakes import ScriptedChatModel

ID = "session-0001"
INTERNAL_J1 = ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")
ANSWER_PRG1 = ModelAnswer(
    recommendations=[RecommendationDraft(program_id="PRG-001", rationale="Fits.", source_ids=["SYN-1001"])]
)


def make(catalog, model=None, store=None, configured=True, factory=None):
    model = model or ScriptedChatModel()
    store = SessionStore() if store is None else store
    app = create_app(
        catalog,
        model_factory=factory or (lambda: model),
        store=store,
        credentials_configured=lambda: configured,
    )
    return TestClient(app, raise_server_exceptions=False), model, store


def post(client, message="hello there", session_id=ID):
    return client.post("/chat", json={"session_id": session_id, "message": message})


# --- /chat


def test_a_new_session_starts_at_turn_one_and_asks(catalog):
    client, model, _ = make(catalog, ScriptedChatModel(updates=[ProfileUpdate(target_specialty="Internal Medicine")]))
    response = post(client)
    body = response.json()
    assert response.status_code == 200
    assert body["session_id"] == ID
    assert body["turn"] == 1
    assert body["status"] == "needs_info"
    assert body["missing"] == ["visa"]
    assert body["recommendations"] == []
    assert body["tool_calls"] == []
    assert "visa" in body["reply"].lower()
    assert model.agent_runs == 0


def test_the_same_session_again_has_the_history_and_turn_two(catalog):
    model = ScriptedChatModel(
        updates=[ProfileUpdate(target_specialty="Internal Medicine"), ProfileUpdate(mentioned_visa=True, visa_need="J-1")],
        final_answer=ANSWER_PRG1,
    )
    client, _, _ = make(catalog, model)
    post(client, "Internal medicine.")
    body = post(client, "J-1.").json()
    assert body["turn"] == 2
    assert body["status"] == "recommendations"
    assert body["missing"] == []
    assert body["recommendations"] == [
        {"program_id": "PRG-001", "rank": 1, "rationale": "Fits.", "source_ids": ["SYN-1001"]}
    ]
    assert "PRG-001" in body["reply"]


def test_a_follow_up_has_the_answer_status(catalog):
    model = ScriptedChatModel(updates=[INTERNAL_J1, ProfileUpdate()], final_answer=ANSWER_PRG1)
    client, _, _ = make(catalog, model)
    post(client, "Internal medicine, J-1.")
    body = post(client, "Why?").json()
    assert body["status"] == "answer"
    assert body["turn"] == 2
    assert body["recommendations"] == []
    assert model.agent_runs == 1


def test_two_sessions_do_not_share_a_profile(catalog):
    model = ScriptedChatModel(updates=[INTERNAL_J1, ProfileUpdate()], final_answer=ANSWER_PRG1)
    client, _, _ = make(catalog, model)
    post(client, "Internal medicine, J-1.", session_id="session-aaaa")
    body = post(client, "Hello", session_id="session-bbbb").json()
    assert body["status"] == "needs_info"
    assert body["missing"] == ["specialty", "visa"]
    assert body["turn"] == 1


# --- input checks


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"session_id": "abc", "message": "hi"}, "session_id"),
        ({"session_id": "has a space", "message": "hi"}, "session_id"),
        ({"session_id": "x" * 65, "message": "hi"}, "session_id"),
        ({"session_id": "bad/slash-1", "message": "hi"}, "session_id"),
        ({"session_id": ID, "message": ""}, "message"),
        ({"session_id": ID, "message": "     "}, "message"),
        ({"session_id": ID, "message": "x" * 2001}, "message"),
        ({"session_id": ID}, "message"),
        ({"message": "hi"}, "session_id"),
    ],
)
def test_a_bad_request_is_a_422_before_any_model_call(catalog, payload, field):
    def forbidden():
        raise AssertionError("the model must not be touched")

    client, _, store = make(catalog, factory=forbidden)
    response = client.post("/chat", json=payload)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert field in error["message"]
    assert len(store) == 0


def test_a_validation_error_does_not_echo_the_message(catalog):
    client, _, _ = make(catalog)
    text = response_text(client.post("/chat", json={"session_id": ID, "message": "q" * 2001}))
    assert "qqqq" not in text


def response_text(response):
    return response.text


def test_a_body_that_is_not_json_is_a_422_in_the_same_format(catalog):
    client, _, _ = make(catalog)
    response = client.post("/chat", content="not json", headers={"content-type": "application/json"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


# --- errors


def test_no_key_is_a_503_that_names_neither_key_nor_path(catalog):
    def no_key():
        raise MissingCredentialsError("GEMINI_API_KEY is not set. Copy agent/.env.example to agent/.env.")

    client, _, store = make(catalog, factory=no_key)
    response = post(client)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_unavailable"
    assert "GEMINI" not in response.text
    assert ".env" not in response.text
    assert len(store) == 0  # no session was created for a request that could not run


def test_a_model_that_cannot_be_reached_is_a_503(catalog):
    class Unreachable(ScriptedChatModel):
        def with_structured_output(self, schema, **kwargs):
            def fail(_):
                raise ConnectionError("connection refused by host")

            return RunnableLambda(fail)

    client, _, _ = make(catalog, Unreachable())
    response = post(client)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_unavailable"
    assert "refused" not in response.text


def test_an_answer_that_does_not_fit_the_form_is_a_502(catalog):
    client, _, _ = make(catalog, ScriptedChatModel(updates=[ValueError("bad json")]))
    response = post(client)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "invalid_model_output"
    assert "bad json" not in response.text


def test_an_unexpected_failure_is_a_500_without_details(catalog):
    client, _, _ = make(catalog, ScriptedChatModel(updates=[RuntimeError("secret detail /Users/x/path")]))
    response = post(client)
    assert response.status_code == 500
    assert response.json() == {"error": {"code": "internal_error", "message": "Something went wrong."}}


def test_the_turn_cap_is_a_429_and_leaves_the_session_unchanged(catalog):
    model = ScriptedChatModel(updates=[ProfileUpdate(), ProfileUpdate(), ProfileUpdate()])
    client, _, store = make(catalog, model, SessionStore(max_turns=2))
    assert post(client).status_code == 200
    assert post(client).status_code == 200
    response = post(client)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "session_full"
    entry = store.get(ID)
    assert entry.turns == 2
    assert len(entry.session.history) == 4
    assert model.update_position == 2  # the third message never reached the model


def test_a_failed_turn_does_not_count(catalog):
    model = ScriptedChatModel(updates=[ValueError("bad"), ProfileUpdate()])
    client, _, store = make(catalog, model)
    assert post(client).status_code == 502
    assert post(client).json()["turn"] == 1


def test_an_unknown_path_and_a_wrong_method_use_the_same_format(catalog):
    client, _, _ = make(catalog)
    missing = client.get("/nowhere")
    wrong = client.get("/chat")
    assert (missing.status_code, missing.json()["error"]["code"]) == (404, "not_found")
    assert (wrong.status_code, wrong.json()["error"]["code"]) == (405, "method_not_allowed")


# --- /health


@pytest.mark.parametrize("configured", [True, False])
def test_health_reports_whether_a_key_is_set_and_never_touches_the_model(catalog, configured):
    def forbidden():
        raise AssertionError("the model must not be touched")

    client, _, _ = make(catalog, configured=configured, factory=forbidden)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_configured": configured}


# --- one request at a time per session


def test_two_requests_for_one_session_run_one_after_the_other(catalog):
    class Slow(ScriptedChatModel):
        active: int = 0
        peak: int = 0

        def with_structured_output(self, schema, **kwargs):
            def read(_):
                self.active += 1
                self.peak = max(self.peak, self.active)
                time.sleep(0.05)
                self.active -= 1
                return ProfileUpdate()

            return RunnableLambda(read)

    model = Slow()
    client, _, _ = make(catalog, model)
    turns = []
    threads = [threading.Thread(target=lambda: turns.append(post(client).json()["turn"])) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert model.peak == 1
    assert sorted(turns) == [1, 2, 3]


# --- starting the service


def test_a_missing_data_folder_stops_the_service_with_a_clear_error(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "chat", "--data-dir", str(tmp_path / "nope")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 2
    assert result.stderr.startswith("error:")


# --- demo limits, CORS, page and docs ---


def make_limited(catalog, limits, hops=1, origins=None):
    app = create_app(
        catalog,
        model_factory=lambda: ScriptedChatModel(),
        credentials_configured=lambda: True,
        limits=limits,
        trusted_proxy_hops=hops,
        cors_origins=origins,
    )
    return TestClient(app, raise_server_exceptions=False)


def test_per_ip_limit_gives_429_in_the_error_format_with_retry_after(catalog):
    from chat.limits import DemoLimits

    client = make_limited(catalog, DemoLimits(per_ip=1, per_day=0))
    headers = {"X-Forwarded-For": "5.5.5.5"}
    first = client.post("/chat", json={"session_id": ID, "message": "hi"}, headers=headers)
    assert first.status_code != 429
    second = client.post("/chat", json={"session_id": ID, "message": "hi"}, headers=headers)
    assert second.status_code == 429
    body = second.json()
    assert body["error"]["code"] == "demo_limit_reached"
    assert "limit" in body["error"]["message"].lower()
    assert int(second.headers["retry-after"]) > 0
    # Another address still gets through.
    other = client.post("/chat", json={"session_id": ID, "message": "hi"}, headers={"X-Forwarded-For": "6.6.6.6"})
    assert other.status_code != 429


def test_global_limit_applies_to_every_address(catalog):
    from chat.limits import DemoLimits

    client = make_limited(catalog, DemoLimits(per_ip=0, per_day=1))
    client.post("/chat", json={"session_id": ID, "message": "hi"}, headers={"X-Forwarded-For": "5.5.5.5"})
    blocked = client.post("/chat", json={"session_id": ID, "message": "hi"}, headers={"X-Forwarded-For": "6.6.6.6"})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "demo_limit_reached"


def test_a_forged_forwarded_for_does_not_escape_the_limit(catalog):
    from chat.limits import DemoLimits

    client = make_limited(catalog, DemoLimits(per_ip=1, per_day=0))
    # The proxy appends the real address (7.7.7.7); the caller changes only the first entry.
    client.post("/chat", json={"session_id": ID, "message": "hi"}, headers={"X-Forwarded-For": "1.1.1.1, 7.7.7.7"})
    again = client.post("/chat", json={"session_id": ID, "message": "hi"}, headers={"X-Forwarded-For": "2.2.2.2, 7.7.7.7"})
    assert again.status_code == 429


def test_an_invalid_request_is_not_counted(catalog):
    from chat.limits import DemoLimits

    client = make_limited(catalog, DemoLimits(per_ip=1, per_day=0))
    bad = client.post("/chat", json={"session_id": "x", "message": "hi"})
    assert bad.status_code == 422
    good = client.post("/chat", json={"session_id": ID, "message": "hi"})
    assert good.status_code != 429


def test_no_limits_by_default(catalog):
    client, _, _ = make(catalog)
    for _ in range(5):
        assert post(client).status_code != 429


def test_cors_allows_only_listed_origins(catalog):
    client = make_limited(catalog, None, origins=["https://demo.example"])
    listed = client.get("/health", headers={"Origin": "https://demo.example"})
    assert listed.headers["access-control-allow-origin"] == "https://demo.example"
    other = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_no_cors_headers_when_no_origin_is_configured(catalog):
    client = make_limited(catalog, None)
    reply = client.get("/health", headers={"Origin": "https://demo.example"})
    assert "access-control-allow-origin" not in reply.headers


def test_page_is_served_with_a_content_security_policy(catalog):
    client, _, _ = make(catalog)
    reply = client.get("/")
    assert reply.status_code == 200
    assert reply.headers["content-type"].startswith("text/html")
    assert "default-src 'none'" in reply.headers["content-security-policy"]
    assert "img-src 'self'" in reply.headers["content-security-policy"]
    page = reply.text
    assert "<title>Program Fit AI Assistant</title>" in page
    assert "/chat" in page
    assert "up to a minute" in page


def test_page_inserts_replies_as_text_not_markup(catalog):
    page = make(catalog)[0].get("/").text
    assert "innerHTML" not in page
    # No script, font, style or image from another origin; only same-origin images.
    for value in re.findall(r'src="([^"]+)"', page):
        assert value.startswith("/img/"), value
    for value in re.findall(r'href="([^"]+)"', page):
        assert value.startswith(("/", "#", "https://github.com/hcakil/", "https://app.nextmatchai.com", "https://nextmatchai.com")), value
    assert "<script src" not in page and "<link" not in page


def _visible_text(page):
    body = page.split("<body>", 1)[1]
    body = re.sub(r"<script>.*?</script>", " ", body, flags=re.S)
    return re.sub(r"<[^>]+>", " ", body)


def test_page_sections_in_order_and_wording(catalog):
    page = make(catalog)[0].get("/").text
    order = [page.index(marker) for marker in ('id="hero-title"', 'id="assistant"', 'id="how"', 'id="nextmatch"', "<footer>")]
    assert order == sorted(order)
    visible = _visible_text(page).lower()
    assert "demo" not in visible and "synthetic" not in visible
    assert "Example data for illustration." in page
    assert page.count('class="example"') >= 3
    for topic in ("Agent with tools", "Checks in code", "Reviewer agent", "MCP server"):
        assert topic in page
    assert 'aria-live="polite"' in page


def test_diagrams_are_served(catalog):
    client = make(catalog)[0]
    for name in ("process-a-agent-run.svg", "process-b-mcp.svg"):
        reply = client.get("/img/" + name)
        assert reply.status_code == 200
        assert reply.headers["content-type"].startswith("image/svg+xml")
        assert reply.content.lstrip().startswith(b"<svg")


def test_other_image_names_are_not_served(catalog):
    client = make(catalog)[0]
    for name in ("langfuse-trace.png", "missing.svg", "..%2F..%2Fagent%2F.env", "../README.md"):
        assert client.get("/img/" + name).status_code == 404


def test_docs_page_is_served(catalog):
    client, _, _ = make(catalog)
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
