## Why

The Program Fit Agent answers one fully described candidate at a time. A person does not arrive that way: they describe themselves in free text, leave out things the agent needs (the specialty, whether they need a visa), and ask follow-up questions after the first answer. A conversational service on top of the agent shows how its guardrails (answers checked in code, sources cited, a bounded tool loop) hold up when the input is a conversation, and gives the repository something a client can call over HTTP and run from a container.

## What Changes

- Add `chat/`, a service that holds a multi-turn conversation per session. The user writes in free text; the service keeps a profile of what it has understood; when the specialty or the visa need is missing it asks for it; when both are known it runs the existing agent and replies with the validated recommendations and their sources; follow-up questions ("why this one?", "any program in Ohio?") are answered from the conversation history and the catalog.
- Serve it with a FastAPI REST API: `POST /chat` (session id and message) and `GET /health`, with an in-memory session store, validated input and one error format.
- Package it as a Docker image built from a Dockerfile in the repository. CI builds the image and runs the tests. No API key in the image or the repository; the key is given when the container runs.
- Reuse the agent's graph, tools, catalog, validation and model loading by importing them (a path dependency, as `mcp/` does); no agent code is copied and `agent/` is not changed.
- Evaluation: four scripted multi-turn conversations with expected behavior, a transcript format, and a new `evals` command that scores saved transcripts offline against the existing answer key. One live run of the scripted conversations is saved and replayed in CI.
- Structured logs per request (session id, latency, outcome, tool calls) and optional Langfuse tracing, as in `agent/`.

## Capabilities

### New Capabilities
- `chat-conversation`: what the service does in a turn: understand, ask, recommend, answer a follow-up, and which parts are decided in code.
- `chat-api`: the HTTP interface, the session store, input limits, error responses, logging and tracing.
- `chat-eval`: the scripted conversations, the transcript format and the offline scoring.
- `chat-packaging`: the container image, the CI job and the rule that no secret is in the image or the repository.

### Modified Capabilities
None. The agent, `mcp/` and the existing eval commands keep their requirements; `evals` gains a new command next to them.

## Non-goals

- Voice, a web interface, persistence across restarts, authentication or user accounts.
- More than one process: the session store is in memory, so one worker is assumed. Horizontal scaling, rate limiting beyond a turn cap, and deployment to a cloud are not part of this change.
- Streaming replies.
- Changing the agent's prompt, graph, tools or validation, or the existing agent eval.
- Real data of any kind; the catalog and every conversation are synthetic.
- Claim-by-claim checking of rationales (a separate, planned change).

## Impact

- New top-level folder `chat/` (code, tests, README, Dockerfile, its own `uv` project with a path dependency on `agent/`). A new top-level folder needs the owner's approval, and `CLAUDE.md` (folder list and the published list) and the root README need a line for it.
- New dependencies, to be added to `chat/` only and only after approval: `fastapi` and `uvicorn` (runtime), and a test client dependency if the installed Starlette needs one (`httpx` is already in the agent's environment).
- `evals/`: a new command and check module for transcripts; existing commands unchanged.
- `data/synthetic/`: `chat_cases.jsonl` and one saved live run of the conversations.
- `.github/workflows/ci.yml`: a `chat` job (tests, image build) and a transcript replay in the `evals` job.
- Live Gemini calls for the one saved run; the key is read from the environment and never printed or stored.
- Root README, `docs/PROGRESS.md`.

## What the conversation can and cannot guarantee

Whether the service asks for a missing field, when it recommends, and what a recommendation may contain are decided in code and tested without a model. What the model decides is how a free-text message is read into the profile and how a follow-up is worded. A wrong reading (for example a visa need the user did not state) is a risk the evaluation measures only on four scripted conversations; the README says so.
