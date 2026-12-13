## Why

When no program matches, the Program Fit Agent gives the right answer ("none") but keeps searching: in three live runs, cand-003 (dermatology) used 17, 8 and 8 tool calls and cand-010 (radiology) 7, 8 and 7, against a budget of 6. Two things push it on: rule 1 of the prompt tells it to try several wordings, and the search tool answers an empty result with "try other wordings or a broader query". Nothing tells it when to stop. This is the one failure the scoring found, and it is documented as a known limit; the change fixes it and measures the fix against the same candidates.

## What Changes

- The graph counts the tool calls it has executed. When the model asks for a tool call that would go past a limit of 6, the call is not executed and the run goes to the final structured answer with a short note that the search limit was reached.
- The empty-search result tells the model to try at most one or two other wordings (a synonym, the specialty name) and, if those also find nothing, to stop and answer that no program fits.
- Re-run the ten candidates live three times with the same model and prompt, save the runs next to the baseline, and put before and after side by side in the README.
- Update the "no stopping rule" known limit in the READMEs to what the new runs show.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `program-fit-agent`: adds a requirement that a run is bounded in tool calls, and that an empty search result guides the model to stop.

## Non-goals

- Changing the system prompt (rule 1 stays as it is, so the effect of the limit and the tool message is not mixed with a prompt change).
- A limit that adapts to the candidate, a per-tool limit, or a smarter stopping decision made by the model.
- Retries, provider fallback and cost caps.
- Replacing the committed `baseline` run that CI replays, or adding the new runs to CI.
- Claim-level checking of rationales, and the keyword-search limits (synonyms).

## Impact

- `agent/`: `graph.py` (counter and routing), `tools.py` (empty-result text), tests, README.
- `data/synthetic/agent_runs/`: three new live run folders (30 runs).
- Root `README.md`, `evals/README.md` if it quotes the numbers, `docs/PROGRESS.md`.
- No change to `evals/` code, the answer key, or CI.
