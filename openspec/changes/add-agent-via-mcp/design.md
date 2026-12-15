## Context

`build_graph(model, catalog)` builds its two tools from the catalog with `build_tools(catalog)`, and the tools only call `catalog.search(query, specialty, visa)` and `catalog.publications_for(program_id)`. The tool descriptions and the result text (`format_programs`, `format_publications`) are written for the model. `validate_answer` and `prompt_version` also take the catalog. `save_run` writes `candidate_id`, `model`, `prompt_version`, `code_version` and the result; `prompt_version` hashes the prompts and the tool names, descriptions and argument schemas. The graph is synchronous (`graph.invoke`). The MCP SDK client is asynchronous. `mcp/` depends on `agent/` (path dependency), so `agent/` cannot depend on the MCP SDK without a cycle.

## Goals / Non-Goals

**Goals:**
- Isolate the effect of running tools through the protocol: change where the call executes, nothing the model sees.
- Reuse the saved-run format and the scoring unchanged.

**Non-Goals:** see the proposal.

## Decisions

**A catalog subclass that calls the server, with no change to `agent/`.** `McpCatalog(Catalog)` in `mcp/` keeps everything local (`get_program`, `programs`, `publications`, used by validation and the version hash) but overrides `search` and `publications_for` to call the server and rebuild `Program` and `Publication` objects from its structured content. The agent's own `build_tools` then wraps it exactly as before, so the tool names, descriptions, schemas and the result text are identical by construction, and `prompt_version` is unchanged. Alternatives: (a) hand the model the server's own tool descriptions through an MCP-to-LangChain adapter; rejected for this change because the model would see different words and the result could not be attributed to the transport (it is a valid second experiment, listed as a non-goal); (b) add a `tools` parameter to `build_graph`; rejected because it changes `agent/` (and its `code_version`) when the subclass makes it unnecessary.

**Validation stays on the local catalog data.** The answer check (program exists, visa fits, sources belong to the program) is the agent's rule, not the tool's. Both read the same files, so it is the same data; routing the check through the server too would test the server twice and change nothing.

**The calls cross a process boundary for real.** The command starts `python -m mcp_server` as a subprocess over stdio and keeps one session open for the whole run, so a candidate costs one server start, not one per call. The sync graph calls the async client through a small bridge that owns a background event loop thread. Alternative: make the graph async; rejected (changes the agent).

**Asking for 10 results, and counting.** The local search returns every match, the server at most 10. The catalog has 16 programs, so only a broad query can match more than 10. The bridge always asks for 10 and the command counts searches that returned exactly 10, so any effect is visible rather than argued away. Not raising the server's cap: that would be a change to the server for the sake of the experiment.

**A rejected search looks like an empty result to the model, and is counted.** The server's input rules are narrower than the local search. The agent's search tool calls `format_programs(catalog.search(...))`, so `McpCatalog.search` can only return a list; there is no place for an error text, and raising makes the graph's tool node stop the whole run (it re-raises every error except invalid-argument ones; read in the installed `langgraph`). So a rejected search returns an empty list, the model sees the empty-result text, the bridge records the rejection with the server's message, and nothing is retried. This is a real difference: a local run would have searched the same text (its matching splits on words and ignores punctuation), so the model may give up on a query that would have worked. The count shows how often. Alternatives: change the agent's tools to return the error text (rejected here: it changes `agent/` and its `code_version`; it can be a later change if the count is not zero); clean the query before sending (rejected: it hides the server's rule). An unknown program id in a publications lookup is different: it is turned into the agent's own `UnknownProgramError`, so the model sees the same error text as before.

**Same format, same scoring, new folder names.** The command saves with the existing `save_run`, so the files have the same fields and `code_version` of the agent modules. The saved file does not say "through MCP"; the folder name (`mcp-1` to `mcp-3`) and the README do. Adding a field would change the run format and the harness for a label. Because `code_version` covers only the agent's modules, the bridge code is not covered by it; the runs are tied to a commit by the commit that adds them.

**Three recorded runs, not one.** The plan asked for one run against `limit-1`. One run cannot tell a transport effect from model variation: the earlier repeats moved a check from 8 to 10 of 10 within the same version. Three runs per version match the earlier tables. This is a deviation from the plan and costs 30 live calls of `gemini-2.5-flash`, the same as one earlier before/after pair.

**The command lives in `mcp/` and the server process does not get the key.** The model key is read from `agent/.env` in the client process, as in a local run. The server is started with a minimal environment (no model key, no tracing keys), checked by a test. Tracing is not offered in this command.

## Risks / Trade-offs

- [The bridge hides a protocol failure] → A failed start or first request stops the run before the model call; a protocol failure mid-run (for example the server process dies) raises and stops the command with an error; it is never turned into an empty result. Only an answer the server gave, a rejection of the input, becomes an empty result.
- [Differences hide in the limits] → The 10-result cap and the server's input rules are counted per set of runs, not assumed away.
- [Model variation looks like an MCP effect] → Three runs per version and the earlier repeat spread as the yardstick; the README states that it cannot separate a small effect from noise.
- [Live runs cost money and time] → Same size as before; the command checks inputs and creates the run folder before the first model call.
- [`code_version` does not cover the bridge] → Documented; the commit ties the runs to the bridge code.

## Open Questions

- Whether the first live run shows a server limit being hit often enough to change the plan (then the cap is a finding, not a fix inside this change).
