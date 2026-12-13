## 1. Dependency and environment

- [x] 1.1 Add `langfuse` to `agent/` (same constraint as `learning/`, with explicit approval) and the three Langfuse variable names, without values, to `agent/.env.example`; confirm `uv sync --locked` and the tests still pass

## 2. Tracing in the run

- [x] 2.1 Let `run_agent` accept optional callbacks and pass them to the graph; tests with a recording handler (it sees the model and tool calls; the result is identical with and without it)
- [x] 2.2 Add the `--trace` flag to the command: check the three variables before any model call, build the Langfuse handler with the candidate id and prompt version as tags, flush at the end; tests with a stand-in handler for the flag, the missing-credentials error (names the variable, no value) and "no flag means no handler"

## 3. A real trace

- [x] 3.1 Run one candidate live with `--trace` (a no-match case such as `cand-003`, where the run wandered), open the trace in Langfuse, and compare its steps, timings and token counts with the tool-call list in the saved result
- [x] 3.2 Document it: `agent/README.md` (how to trace, what a trace shows that the result does not, the privacy note) and `docs/PROGRESS.md`
