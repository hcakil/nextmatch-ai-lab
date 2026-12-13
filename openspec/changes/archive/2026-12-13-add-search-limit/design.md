## Context

`agent/src/agent/graph.py` builds `assistant <-> tools` with `tools_condition`, then `finalize`. Nothing bounds the loop except LangGraph's default recursion limit, which raises an error instead of giving an answer. The saved runs record the tool calls from the `AIMessage`s in the state, and the `tool_budget` check in `evals/` fails a run above 6 calls (non-blocking). Measured: the eight candidates that have a matching program use 2 to 5 calls; the two without one use 7 to 17.

## Goals / Non-Goals

**Goals:**
- A run can never exceed 6 tool calls, whatever the model does.
- A run that hits the limit still ends with a normal, validated answer.
- Before and after are measured on the same ten candidates and the same model and prompt.

**Non-Goals:**
- Changing the prompt, the model, the answer key or the scoring.
- A smarter stopping decision made by the model.

## Decisions

**The limit is enforced in the graph, not asked of the model.** A prompt rule can be ignored; a counter cannot. After the `assistant` node, a conditional edge checks the executed count plus the calls just requested. If it stays within 6, the run goes to `tools` as before. If not, it goes to a new `limit` node. Alternative: LangGraph's `recursion_limit`; rejected because it raises `GraphRecursionError` and the run produces no answer.

**The `limit` node drops the over-limit `AIMessage` and adds a note, then goes to `finalize`.** An `AIMessage` with tool calls and no matching tool results is invalid for the next model call, so the message is removed (by id) instead of answered. A short human message says the search limit was reached and to answer from what was found. Because the dropped message is gone from the state, its calls never reach the run trace, and the `tool_budget` check sees only executed calls. Alternative: answer each refused call with a tool message saying "limit reached"; rejected because the trace would count calls that never ran.

**The limit is 6, the same number as the `max_tool_calls` of every case.** Normal candidates use at most 5, so they are not cut, but the margin is one call (cand-004 and cand-007 reached 5 in some runs). If a case needs more, its `max_tool_calls` and this constant change together. The limit counts all tools, because the scoring does.

**The empty-search text carries the stop rule.** `format_programs` already returns a fixed sentence for no match; it changes to say "try at most one or two other wordings (a synonym or the specialty name); if those also match nothing, stop searching and answer that no program fits". This is the soft guidance; the limit is the hard one. Neither changes the system prompt, so rule 1 ("try more than one wording") stays.

**Measure with the same method as the baseline.** Three live runs of the ten candidates, saved with `--save` into new folders next to `baseline`, scored with the existing command. Success: `tool_budget` 10 of 10 in all three runs, and the other four checks no lower than before (10 of 10).

## Risks / Trade-offs

- [The limit cuts a search that would have found the program] → The normal candidates stay at 5 or fewer, and `expected_program` is scored in every run; a drop there is the signal.
- [The saved prompt version does not change] → The version hashes the system prompt, the final request and the tool descriptions, not the graph or the text a tool returns. The new runs therefore carry the same `prompt_version` as the baseline. The run folder name (and the README) tells them apart; a later change could add the limit and the tool text to the hash.
- [Gemini is not deterministic] → Three runs per candidate, as for the baseline; the README keeps the small-sample warning.
- [Ending at the limit gives a worse answer than a natural stop] → The final structured answer is validated as always, and a candidate with a real match that is cut off would fail `expected_program`.

## Open Questions

- Whether the limit should later also appear in the prompt, once there is a measured reason to change the prompt.
