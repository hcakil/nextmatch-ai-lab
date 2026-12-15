## 1. Bridge

- [x] 1.1 `McpCatalog` and the sync bridge in `mcp/`: start the server over stdio with a minimal environment, keep one session, `search` and `publications_for` through it, rebuild the models from structured content, raise `UnknownProgramError` for an unknown id, turn a rejected search into an empty list and count it with the server's message; tests with a real server subprocess (a match, no match, unknown id, a rejected call, the 10-result count) and a test that the server environment holds no model key

## 2. Command

- [x] 2.1 A command in `mcp/` that runs one candidate or a folder of candidates through the bridge with the agent's own `run_agent`, saves with `save_run`, checks inputs and creates the run folder before the first model call, and prints the counts of capped searches and rejected calls; tests with a scripted model; a test that `prompt_version` equals the local one

## 3. Live runs

- [ ] 3.1 Record `mcp-1`, `mcp-2`, `mcp-3` (10 candidates each, live Gemini, key never printed); score each with `python -m evals agent` against the answer key; collect the counts

## 4. Results and docs

- [ ] 4.1 Results table and honest reading in the root README and `mcp/README.md` (same three-run layout, what the comparison cannot show, the limit counts); `docs/PROGRESS.md`
- [ ] 4.2 `openspec validate add-agent-via-mcp --strict`; sync the spec and archive the change after review
