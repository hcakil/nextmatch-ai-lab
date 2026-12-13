## Why

The saved runs and the scoring show what the Program Fit Agent answered and how many tools it called, but not what happened inside a run: which prompt each model call received, how long each step took, how many tokens it used. When a run wanders (dermatology: 17 searches) or a rationale overstates a source, the result file cannot say why. A trace can. This is also the learning goal of the observability bonus unit: trace the agent and compare the trace with the tool-call list in the result.

## What Changes

- Add an optional `--trace` flag to `python -m agent`. With it, the run is sent to Langfuse as a trace (every model call, every tool call, timings and token counts). Without it, nothing changes and nothing is sent.
- The trace carries the candidate id and the prompt version as tags, so a trace can be matched to a saved run.
- With `--trace` and no Langfuse credentials in the environment, the command stops with a clear error before any model call, as it does for a missing Gemini key.
- Add `langfuse` as a dependency of `agent/`, and the three Langfuse variable names (without values) to `.env.example`.
- Document what a trace shows that the result does not, based on one real trace compared with the result's tool-call list.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `program-fit-agent`: adds a requirement for optional tracing.

## Non-goals

- Tracing in CI or in any automated test that calls a real service. Tests use a recording stand-in for the Langfuse handler.
- Langfuse evaluators, an LLM judge, user feedback scores, uploading the ten cases as a Langfuse dataset, and cost dashboards. These are separate, later work.
- Changing how runs are saved or scored.
- Sending anything but synthetic data. Real candidate or program data must never be traced.

## Impact

- `agent/`: a new dependency (`langfuse`), a small change in `run_agent` and in the command, tests, README.
- `agent/.env.example`: three variable names.
- No change to `evals/`, to the data, or to CI.
