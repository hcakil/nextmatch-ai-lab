## 1. The limit in the graph

- [x] 1.1 Add the limit (a named constant, 6): count executed tool calls, route to a new `limit` node when the next requested calls would exceed it, drop the over-limit message, add the note, go to `finalize`. Tests with a scripted model: within the limit, a model that never stops (6 executed, trace of 6), a batch that crosses the limit (5 executed, 2 refused, trace of 5), and a validated answer after the limit

## 2. The empty-search text

- [x] 2.1 Change the no-match sentence in `format_programs` as described in the design; update its tests; check that the tool test for a matching search is unchanged

## 3. Measure

- [x] 3.1 Run the ten candidates live three times (same model, same prompt) with `--save` into new folders under `data/synthetic/agent_runs/`; score each with `python -m evals agent`
- [x] 3.2 Compare with the baseline: `tool_budget` and the other four checks per run, and the tool calls of cand-003 and cand-010; note any candidate whose first choice changed

## 4. Document and close

- [x] 4.1 Update the root `README.md` (results: before and after, the known limit) and `agent/README.md` (known limits, the stop rule); `evals/README.md` only if it quotes the old numbers
- [x] 4.2 `docs/PROGRESS.md`; `openspec validate add-search-limit --strict`; archive the change after the user has reviewed it
