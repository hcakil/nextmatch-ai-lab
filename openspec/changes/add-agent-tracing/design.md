## Context

`agent/` builds a LangGraph graph and runs it with `run_agent`. Unit 2 of the course already used Langfuse with the LangChain callback handler (`learning/hf-agents-course/langgraph-email/email_workflow.py`), so the pattern is known: create a `CallbackHandler`, pass it in `config={"callbacks": [handler]}`. The agent project has its own environment and lock file, and CI installs it with `uv sync --locked`.

## Goals / Non-Goals

**Goals:**
- See inside one real run: model calls, tool calls, timings, tokens.
- Zero effect on the default path: no flag means no import of Langfuse code that sends data, no request, no new failure mode.

**Non-Goals:**
- Evaluation features of Langfuse, CI use, and anything that changes the result or the saved run.

## Decisions

**An opt-in `--trace` flag, off by default.** Tracing sends data to a third-party service, so it is explicit, per run. The default command, the tests and CI never contact Langfuse. Alternative: trace whenever credentials exist; rejected because a key in `.env` would silently turn every run into an outgoing request.

**`run_agent` takes an optional list of callbacks and passes it to `graph.invoke` as `config={"callbacks": [...]}`.** The graph and the result are untouched. The command builds the Langfuse handler only when the flag is set and passes it in. Tests pass a recording handler and assert on what it saw, so no real service is involved. Alternative: set a global tracer; rejected because it hides the dependency and is hard to test.

**Langfuse is imported inside the function that builds the handler.** Importing the SDK only when tracing is requested keeps the default path free of it, and keeps the credential check close to the use.

**Credentials come from the environment (the existing `agent/.env`).** The command checks the three variables before any model call. Variable names are listed in `.env.example`; values never are.

**Tags: candidate id and prompt version.** They are the same values a saved run holds, so a trace and a saved run can be matched. The exact way to pass tags through the callback config depends on the installed Langfuse version and is confirmed against it during implementation, then recorded in the README.

**Flush before exit.** The command is short-lived, so the Langfuse client is flushed at the end; otherwise the last events can be lost.

## Risks / Trade-offs

- [Data leaves the machine] → Only synthetic candidates and catalog exist in this repository, and the README says that real data must not be traced.
- [A new dependency changes the lock file] → The dependency is added with explicit approval, and CI's `uv sync --locked` is checked after the push.
- [Langfuse API differs between versions] → The learning project already uses `langfuse>=5.3.0`; use the same constraint and confirm the import path before writing code.
- [Tracing changes timing or behavior] → A scripted-model test asserts that the result is identical with and without the flag.

## Open Questions

- Whether a Langfuse evaluator (judge) should later score rationales automatically, or whether the claim-level check should stay in `evals/`. Decided in the claim-level change, not here.
