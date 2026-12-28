## Context

The agent is a one-shot LangGraph graph: `run_agent(candidate, catalog, model)` takes a complete `CandidateProfile`, loops assistant and tools (at most 6 calls), asks the model for a typed `ModelAnswer`, and returns a `RecommendationResult` checked in code (`validate_answer`: program exists, visa fits, sources belong to the program, no duplicate). `build_tools(catalog)` makes the two tools; `load_model()` reads `GEMINI_API_KEY` from the environment (or `agent/.env` when that file exists); `tracing` builds an optional Langfuse handler. The catalog has 16 programs with a two-letter state code and 22 publications. `mcp/` shows the pattern for a new project that imports `agent/` through a path dependency. Neither Docker nor FastAPI is installed on this machine or in any lock file yet.

## Goals / Non-Goals

**Goals:**
- A conversation whose important decisions (is something missing, may we recommend, what may a recommendation contain) are made in code and tested without a model.
- The agent reused by import, unchanged.
- An evaluation that fits the existing offline pattern: saved transcripts, an answer key, a replay in CI.

**Non-Goals:** see the proposal.

## Decisions

**A thin chat layer in plain Python around the existing graph, not a new graph.** One turn is a short sequence the code controls: read the message into the profile, decide, then either ask, run the agent, or answer a follow-up. A second LangGraph graph would hide that sequence in edges and make "the code decides" harder to read and test. The recommendation step is `run_agent` itself, so the graph, tools and validation are reused exactly. Alternative: one big conversational graph with memory (checkpointer); rejected because it moves the missing-field decision into the model's hands, which is what the guardrails are meant to prevent.

**One structured model call per turn reads the message into profile updates.** The call returns optional values for specialty, research summary, preferred state, a stated visa need, and a flag saying whether the user said anything about visas at all. The flag is what separates "no visa needed" from "not asked yet". The merge into the profile is code: a stated value replaces the old one, an absent one keeps it. The specialty is kept as the user's words mapped to the catalog's specialty names when they match (case-insensitive); an unmatched specialty is still stored, and the agent's own search and no-match handling deal with it, so "dermatology" is a legitimate profile that ends in "no program fits". Alternative: regular expressions; rejected, free text is the reason for the model. The instruction says a question about programs in a state ("any program in Ohio?") is not a preferred state; the first live run showed the model reading it as one, which re-ran the agent instead of listing the state's programs.

**The questions are fixed texts.** A missing specialty and a missing visa need each have one question, and two missing fields give one combined message. This is deterministic, so the "asks for the missing field" behavior can be asserted exactly and scored offline. A model-worded question would read better and could not be asserted. Cost: a stiff sound. A later change could let the model phrase it within a code-checked rule.

**The visa need is stored as three states.** `UNSET`, `NONE`, or a visa type string. `NONE` maps to the agent's `visa_need=None`; `UNSET` blocks the recommendation. A missing research summary is not blocking: it is passed to the agent as "Not stated by the candidate." and the system prompt's rules about claiming only shown overlap apply. The preferred state is stored and sent to the agent as the agent already supports it.

**Recommendation replies are built from the validated result, not written by the model.** A template turns each validated recommendation into program id, institution, rationale and sources. Anything the validation rejected is not shown (the count is logged). This means the model's free text never reaches the user on a recommendation turn, so the strongest guarantees of the agent carry over unchanged. Cost: the reply is a list, not a conversation; the follow-up path is where the model talks.

**Rerun only when a stated part of the profile changed.** After a recommendation the code compares the profile with the one used for it. A changed specialty, visa need or preferred state runs the agent again; anything else is a follow-up. A new research summary alone does not rerun, to keep cost predictable; it is recorded and used in follow-ups.

**Follow-ups use the model with the agent's two tools plus one chat-only tool.** The model gets the history, the last validated result and the tools. The catalog search matches words in the specialty and the research areas, never the state, so "any program in Ohio?" cannot be answered with `search_programs`. A small read-only tool `list_programs_by_state(state_code)` is added in `chat/`, built on the catalog's program list, with the same text format as the agent's search results. It takes a two-letter code; the model maps "Ohio" to "OH". This is the one tool that is not the agent's, and it changes nothing in `agent/`. Alternative: add a `state` filter to the agent's search; rejected for this change because it would change the agent's tool schema (and so its `prompt_version`) for a feature only the chat uses. The follow-up loop is a small bounded loop in `chat/` running the tools directly and using the agent's `MAX_TOOL_CALLS`; it is not a copy of the agent graph (no final structured answer, free-text reply). `ToolNode` was tried first and needs a running graph, so a bad tool name or bad arguments are caught in a small helper and returned to the model as text.

**Follow-up replies are checked in code against what the session has seen.** The reply text is scanned for program ids (`PRG-` followed by digits) and publication ids (`SYN-` followed by digits). Every id must exist in the catalog and must have appeared in a tool result or recommendation of this session. This catches invented ids, the failure the agent already guards against. It does not check what the model says about a real id, or whether a program it mentions fits the visa (a follow-up may correctly name a program that does not fit in order to say so). A failing reply is replaced by a fixed text and logged. This limit is stated in the README.

**FastAPI with synchronous handlers.** The graph and the tools are synchronous, so the handlers are plain `def` functions that FastAPI runs in a thread pool. A per-session lock serializes requests for one session; different sessions run in parallel. One uvicorn worker (documented): the store is a dict.

**Sessions are an ordered dict with limits.** At most 1000 sessions (least recently used dropped), 30 turns per session, 60 minutes idle. Time is injected so tests do not sleep. The caller chooses the session id (8 to 64 safe characters); there is no authentication, so a session id is not a secret and the README says the service is for local and demo use.

**Errors have one shape.** Exception handlers map the validation error (422), the agent's `MissingCredentialsError` (503, `model_unavailable`), `InvalidModelOutputError` (502, `invalid_model_output`), the turn cap (429, `session_full`) and anything else (500, `internal_error`, details only in the log) to `{"error": {"code", "message"}}`. FastAPI's default validation body is replaced so every error looks the same.

**Logs are one JSON line per request on stderr, without message text.** The standard `logging` module with a small JSON formatter; no new dependency. Fields: session id, turn, outcome, latency, tool names, and the count of rejected recommendations. The user's words are free text and could hold personal details even in a demo, so they are not logged; the saved evaluation transcripts are the place where text is kept, and only for synthetic conversations.

**Tracing reuses `agent.tracing`.** Switched on by an environment variable (`CHAT_TRACE=1`) and its Langfuse keys; the session id goes to the trace as the Langfuse session. Off by default; with it off the Langfuse library is not imported, as in the agent.

**Evaluation: cases reference the agent's answer key.** `chat_cases.jsonl` lines name an `answer_key` (a `cand-0NN` id in `agent_cases.jsonl`), the user messages, and per turn the expected status (`needs_info`, `recommendations`, `answer`) and, where it applies, the missing field. The acceptable and forbidden programs come from the agent case, so the chat is scored against the same key as the agent: one place to change. Transcripts are one JSON file per case. The scoring lives in `evals/` as a new command beside `agent`, written without importing `chat/` (like the agent scoring, it reads files). The four cases: visa omitted (asks, then answered, then recommends); specialty omitted; everything in the first message, then "any program in Ohio?"; a visa-sensitive candidate whose forbidden programs must not appear. A conversation runner in `chat/` plays the cases against the service object with the live model and saves the transcripts; the single saved live run is replayed in CI.

**Docker: a Dockerfile in `chat/` built from the repository root.** The build needs `agent/` and `data/synthetic/` as well as `chat/`, so the context is the root and the file is `chat/Dockerfile`, with a `.dockerignore` at the root that excludes `.env` files, `learning/`, `docs/00-PLAN.md`, `.git`, run outputs and the other projects' virtual environments. Base: a slim Python image; `uv` from its official image to run `uv sync --locked --no-dev`; a non-root user; port 8000; `HEALTHCHECK` calls `/health`. The key is passed with `-e GEMINI_API_KEY` at run time. Docker is not installed on this machine, so the first real build is in CI; a task makes that the explicit check, and the Dockerfile is kept simple for that reason.

**CI.** A `chat` job: `uv sync --locked`, `uv run pytest`, `docker build`, then start the container without a key and call `/health` (the one network call of the job, to localhost). The `evals` job gets a step that scores the saved chat run.

## Risks / Trade-offs

- [The model misreads a message into the profile (for example invents a visa need)] → The merge rule only accepts the visa flag when the model says the user spoke about visas, tests cover the merge in code, and the four scripted conversations measure it live; the README says four conversations are not a rate.
- [Fixed questions sound stiff] → Accepted for v1 to keep the behavior assertable.
- [The follow-up reply can still be wrong about a real id] → Only ids are checked; the README states it. The recommendation turns carry the strong guarantees.
- [`list_programs_by_state` is outside the agent's tool surface] → It is read-only, small and only used in follow-ups; the recommendation step keeps the agent's exact tools, so the existing evaluation of the agent is not touched.
- [In-memory sessions are lost on restart and not shared between workers] → Stated non-goal; one worker.
- [A client-chosen session id can be guessed by another client] → No authentication is a stated non-goal; demo use only, stated in the README.
- [Docker cannot be tried locally] → CI is the first build; the Dockerfile is minimal; a smoke call in CI shows the container starts.
- [New dependencies (`fastapi`, `uvicorn`)] → Asked for before adding, added to `chat/` only.

## Open Questions

- The folder: a new top-level `chat/` (proposed) or a subfolder of `agent/`. A new top-level folder needs the owner's approval, and `CLAUDE.md` lists the folders.
- The name of the follow-up state tool and its code format (two-letter codes), if the owner prefers full state names.
- Whether the saved live run should be repeated for a small spread (the plan asks for one).
