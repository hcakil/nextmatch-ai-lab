# mcp

A small, read-only [Model Context Protocol](https://modelcontextprotocol.io) server over the synthetic program catalog. It offers the two tools the Program Fit Agent uses, so any MCP client can call them. All data is synthetic.

The server does not run the agent and calls no model: it needs no API key and makes no network call.

## What it offers

| Kind | Name | What it does |
|---|---|---|
| Tool | `search_programs` | Keyword search over specialty and research areas, best match first. Inputs: `query`, optional `specialty`, `visa`, `max_results` (1 to 10, default 5). |
| Tool | `get_program_publications` | The publications linked to one program id. An unknown id is a tool error that names the id. |
| Resource | `catalog://programs` | Every program, as a JSON list. |

Both tools are marked read-only, declare an input and an output schema, and return structured content plus the same data as JSON text. There are no prompts and no tool that writes. Transport: stdio only.

When a search matches nothing, the result is an empty list and the message "No program matched. The search matches words, not meaning." The message describes the result; it does not tell the client what to do. (The agent's own empty-search message tells its model to retry once or twice and then stop. That is written for one known client; this server has unknown clients.)

## Run it

```
cd mcp && uv sync
uv run python -m mcp_server                       # waits for a client on stdin; Ctrl-D ends it
uv run python -m mcp_server --data-dir <folder>   # folder with programs.jsonl and program_publications.jsonl
```

`mcp/` is its own `uv` project. It uses the catalog, loader and models of `agent/` through a path dependency (no copied code), so `uv sync` here also installs the agent's dependencies, although the server imports only `pydantic` and `rank-bm25` from them. A missing or invalid data file stops the server at start with an error on stderr that names the file; nothing is written to stdout except protocol messages.

## Connect a client

Claude Code, for one session without changing any saved configuration (replace the path):

```
claude --mcp-config mcp.json --strict-mcp-config
```

```json
{"mcpServers": {"programs": {
  "command": "uv",
  "args": ["--directory", "/ABSOLUTE/PATH/TO/nextmatch-ai-lab/mcp", "run", "python", "-m", "mcp_server"]
}}}
```

A saved registration is `claude mcp add programs -- uv --directory <path> run python -m mcp_server` (see the [Claude Code MCP docs](https://code.claude.com/docs/en/mcp)); a client may need the absolute path to `uv`.

## What was checked

- **Tests** (`uv run pytest`, 52 tests, no network, no key, no model): a client in the same process calls every tool and reads the resource; each bad input, the limit, the unknown id and the start-up errors are covered. Bad input is shown not to reach the catalog. The bridge and the agent command below are tested against a real server subprocess with a scripted model.
- **One run with a real client.** Claude Code was started with the config above and asked to search and then fetch publications. The server connected, the client called `search_programs` and then `get_program_publications` with valid arguments, and got structured results. The client noticed that `visa` takes one value and searched J-1 only. This run is a manual check, not part of CI.
- **The agent through the server** (next section): 30 live runs, scored with the same answer key as the local runs.

## Run the agent through the server

```
uv run python -m mcp_server.agent_run ../data/synthetic/candidates --save ../data/synthetic/agent_runs/mcp-1
```

This runs the Program Fit Agent from `agent/`, unchanged, with each tool call sent to the server over stdio. It needs the model key in `agent/.env`, as a local run does; the key is not passed to the server process. How it works:

- `McpCatalog` is a `Catalog` whose `search` and `publications_for` ask the server. The agent builds its two tools from a catalog, so the model sees the same tool names, descriptions, argument schemas and result text as in a local run (`prompt_version` is the same; a test compares them). Answer validation still reads the local copy of the same files.
- The graph is synchronous and the MCP client is not, so the session lives on a background event loop (`McpBridge`).
- Runs are saved in the same format as local runs, so `python -m evals agent` scores them. Before the first model call the command checks the candidates, the catalog, the save folder, the credentials and that the server starts.
- It reports, per candidate and in total, how many searches returned the server's largest allowed number of programs (10) and how many calls the server rejected. A rejected search reaches the model as an empty result, because the agent's tools turn a list into text and have no place for an error; a server failure in the middle of a run stops the command with an error instead.

Results are in the [root README](../README.md#results): three runs (`data/synthetic/agent_runs/mcp-1` to `mcp-3`) scored 10 of 10 on every check, the same as the three local runs after the search limit, and none of the 53 searches hit the server's limits.

## Security notes

- **Read-only by construction.** The tool functions only read the catalog loaded at start. There is no write path, no file access after start, no network call and no credential. The read-only marker on each tool is a hint for clients, not a guarantee: the protocol says clients must treat annotations from an untrusted server as untrusted. The guarantee is the code, and the tests that list exactly two read-only tools.
- **Validated input.** A query is 1 to 200 characters, other text fields 1 to 50, only letters, digits, spaces and `, . ' - / ( )`, and a text that is only spaces is rejected. `max_results` is 1 to 10. A rejected call is a tool error and never reaches the catalog.
- **Bounded output.** At most 10 programs per search. Publications per program are few in this catalog; a larger catalog would need its own cap.
- **Results are data.** The server returns catalog text unchanged and adds no instruction of its own. A client must still treat every tool result as untrusted text: whether a model obeys text inside a result is the client's concern, not something a server can prevent. The tool descriptions say that results are catalog data.
- **No real data.** Only the synthetic catalog is served.

## Known limits

- **stdio only.** No HTTP, no authentication, one client at a time. Streamable HTTP is part of the protocol and is not built here.
- **Keyword search only**, as in the agent: synonyms do not match, and the `visa` filter takes one value.
- **The agent run does not test the server's limits.** None of its searches returned 10 programs or was rejected. A query with characters the server refuses would give the model an empty result where a local search would have found programs.
- **The model is not shown the server's own tool descriptions** in the agent run. It gets the agent's, to keep the instructions identical; a model that discovers tools from the server is a different experiment.
- **`code_version` does not cover the bridge.** It hashes the agent's modules only; the runs are tied to the bridge code by the commit that added them.
- **The path dependency is heavy.** The server environment contains the agent's model libraries it never imports. A shared catalog package would remove that, at the cost of restructuring `agent/`.
- **SDK version.** Built and tested with `mcp` 2.3.0 (specification revision 2026-07-28). Older tutorials describe `FastMCP`, which this version renamed to `MCPServer`.
