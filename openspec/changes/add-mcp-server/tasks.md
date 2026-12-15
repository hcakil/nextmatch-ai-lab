## 1. Project and dependency

- [x] 1.1 Create `mcp/` as its own uv project with a path dependency on `agent/` (ask before adding the `mcp` dependency; range `>=2.3,<3`); confirm `uv sync --locked` works in a clean checkout and in CI before writing more code. If the path dependency does not resolve, stop and revisit the design

## 2. Server with the first tool

- [ ] 2.1 A `MCPServer` that starts over stdio, loads the catalog from `--data-dir` (default `data/synthetic`) and stops with the loader's error on a missing or invalid file; log to stderr only; tests with the in-process `Client`: the tool list, and the start-up error
- [ ] 2.2 `search_programs` with the input validation, the limit and the message field; tests: a match, filters, no match, the limit, empty query, too long, disallowed characters, limit out of range

## 3. Second tool and resource

- [ ] 3.1 `get_program_publications` with a tool error for an unknown id; tests: a program with publications, a program without, an unknown id
- [ ] 3.2 The catalog resource; tests: it lists every program; the structured content and the JSON text agree for each tool; a catalog entry that reads like an instruction is returned unchanged

## 4. Real client

- [ ] 4.1 Register the server in a real client on this machine, run one search and one publications lookup through it, and record what worked and what did not; take a screenshot that shows no account name, e-mail address or key

## 5. Document and close

- [ ] 5.1 `mcp/README.md` (what it is, the tools, how to run and connect, security notes, known limits); root `README.md` (the `mcp/` row, the architecture diagram); a CI job for `mcp/` with no network and no key
- [ ] 5.2 `docs/PROGRESS.md`; `openspec validate add-mcp-server --strict`; archive the change after review
