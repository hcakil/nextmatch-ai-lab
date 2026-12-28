# Week 5 — MCP server (starts Mon 14 December 2026; originally 22–28 December)

Goal: an MCP server that exposes the Program Fit Agent's two tools to other clients, tested with a real MCP client, with its own README section, and the agent scored once through the server with the same answer key. The DeepLearning.AI Agentic AI course and the Flutter integration move to Week 6.
Total time: ~14–16 hours (about 2–3 hours per day). The project is ahead of the original calendar (Week 4 was finished in Week 3), so this week starts on Mon 14 December instead of Mon 22 December; the day headings below are Day 1 to Day 7 of the week. Real progress is tracked in `PROGRESS.md`.

Prerequisites (from Week 4): `add-agent-eval`, `add-agent-tracing`, `add-search-limit` and `add-code-version` are archived; the specs in `openspec/specs/` are `eval-checks`, `eval-records`, `eval-runner`, `program-catalog`, `program-fit-agent`, `agent-eval-cases`, `agent-eval-checks` and `agent-eval-runner`; `agent/` has 108 tests, `evals/` 112; CI replays the run `limit-1` against the answer key; the repository is public.

Note on sources: do not rely on memory for the MCP protocol or the Python SDK. Before coding, read the current specification and SDK documentation (start from https://modelcontextprotocol.io and the official SDK repositories linked there), and write down in the spec which transport, which SDK package and which version were confirmed. Microsoft lesson 11 (already read) only gives the concepts: host, client and server, and the primitives tools, resources and prompts.

## What Week 4 left (input for this week)
- The two tools already exist as plain Python in `agent/src/agent/tools.py` (`search_programs`, `get_program_publications`) over `agent/src/agent/catalog.py`; they return text that carries the ids. An MCP server can wrap the same functions.
- Every tool call of the agent is capped at 6 per run in the graph. A server has no such cap: decide whether the server needs its own limits (size of a result, rate), or whether that stays the client's job.
- Open and not part of this week's goal: a claim-level check of rationales (probably an LLM judge) and the Node.js 20 warning in CI.

## Day 1 (Mon 14 Dec) — Spec: `add-mcp-server` (3 hours)
- [x] Read the current MCP specification and the Python SDK docs; note the confirmed transport options, SDK package and version
- [x] Confirm the SDK API in its current docs before writing the spec: recent docs build a server with `MCPServer` (`from mcp.server import MCPServer`), older versions used `FastMCP`. Write down the package, the version and the class the spec relies on.
- [x] `/opsx:propose add-mcp-server` (spec first). Decisions, with the recommendation to start from:
  - Tools: the two existing tools only (`search_programs`, `get_program_publications`). They are deterministic, need no API key and can be tested in CI. The whole agent as one tool is out of scope for v1 (it would bring the Gemini key and model cost into the server).
  - Primitives: tools, plus the catalog as one read-only resource. No prompts in v1.
  - Transport: stdio only in v1 (local clients such as Claude Code connect to it directly). HTTP, auth and deployment are out of scope.
  - Code location: `mcp/` as its own uv project, reaching the catalog through a path dependency on `agent/`. No copied code.
  - Result format: structured content with an output schema, built from the existing pydantic models; the same data also as JSON text in the content, for clients that read only text. Confirm in the current spec how a tool must fill both.
  - Errors and limits: unknown program id, empty query, a maximum number of results per call.
  - Security (its own section in the spec): the tools only read; the tools make no network calls; every input is validated (length, allowed characters, known visa types); results have a size cap; catalog text is returned as data, and the spec states that text inside a result is never an instruction to the client (prompt-injection note); no real data and no keys anywhere in `mcp/`.
  - Tests: an in-process client against the server (no network) for every tool and error case; one manual test with a real client.
- [x] `openspec validate add-mcp-server --strict`

## Day 2 — The server skeleton (3 hours)
- [x] Create `mcp/` as its own uv project; add the SDK dependency (ask before `uv add`)
- [x] A server that starts and lists its tools; test it without any real client
- [x] Load the synthetic catalog the same way `agent/` does (no copy of production code, synthetic data only)

## Day 3 — The tools (3 hours)
- [x] `search_programs` and `get_program_publications` as server tools, same behavior as in the agent (the same empty-search hint, the same "unknown program id" error)
- [x] Tests: a tool call through the in-process client for a match, an empty search, an unknown program id, and a query with a visa filter
- [x] Decide and implement the limits from the spec

## Day 4 — A real client (2 hours)
- [x] Connect the server to a real MCP client on this machine (for example Claude Code) and run one search and one publications lookup through it; record what worked and what did not (synthetic data only; no secrets in any client configuration file that goes into the repository)
- [x] Save one screenshot or a short screen recording of a client calling the server, for the README (check it shows no account names, e-mail addresses or keys) (done as the animated walk-through `docs/img/process-b-mcp.svg`)

## Day 5 — README and CI (3 hours)
- [x] `mcp/README.md`: what it is, the tools, how to run it, how to connect a client, known limits
- [x] Root `README.md`: replace "Not started yet" for `mcp/`, update the architecture diagram and the "What is here" row
- [x] CI: a job for `mcp/` (`uv sync --locked`, `uv run pytest`); no network and no key
- [x] README: add the client screenshot or recording from Day 4 and the security notes from the spec

## Day 6 — The agent through MCP (2.5 hours)
- [x] Run the Program Fit Agent against the MCP server's tools instead of its local tools (spec the change first; one change at a time). Score one live run with the same answer key and compare it with `limit-1`; the goal is to show that going through MCP does not change behavior. Save it as its own run folder with its code version.
- [x] Optional if time is left: the claim-level check of rationales as its own OpenSpec change (`/opsx:propose`), starting from the `cand-009` example, or the Node.js 20 action bumps in CI (done as `add-multi-agent-review`, session 12; the Node.js bumps stay open)

## Day 7 — Wrap-up (1 hour)
- [x] Archive `add-mcp-server` when its tasks are done
- [x] `PROGRESS.md` is up to date
- [x] Update the Week 4 and earlier files so the finished items are ticked
- [x] Create the Week 6 file (`01-WEEK-6.md`) together (HF Unit 4 final challenge, DeepLearning.AI Agentic AI, the Flutter interface notes, the claim-level check if not done, polishing)

## Open items from earlier weeks
- [ ] The CI actions use Node.js 20 and GitHub warns about it; bump `actions/checkout`, `astral-sh/setup-uv` and `actions/upload-artifact` when new versions are confirmed
- [ ] Hugging Face Unit 4 (final challenge; the completion certificate needs a benchmark score of at least 30%, per the course's Unit 0 page) stays in Week 6
- [x] A claim-level check of rationales; the first example is the `cand-009` sentence "It accepts J-1 visas, which fits your lack of visa needs"
- [ ] DeepLearning.AI Agentic AI (Andrew Ng): moved to Week 6; confirm first that it is free to audit and how long it is
- [ ] Flutter integration (production side, not in this repository): moved to Week 6; only the interface (the result's JSON fields) may be written down in `docs/`, never production code or real data

## How we work
- Done in Weeks 5 and 6 together: the chat service (`add-chat-service`), the public demo guardrails (`add-chat-demo-deploy`) and the reviewer (`add-multi-agent-review`) were built after the MCP server, before this file was closed.
- Review mode: Claude writes the code in small steps after a short explanation and the owner reads and reviews; one task at a time unless the owner asks for a whole group.
- Spec before code: no server code before the `add-mcp-server` spec is validated.
- Commit after each task group; messages in English, without attribution trailers. A push needs the owner's OK, because the repository is public.
