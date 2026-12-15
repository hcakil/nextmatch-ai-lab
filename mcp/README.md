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

- **Tests** (`uv run pytest`, 34 tests, no network, no key): a client in the same process calls every tool and reads the resource; each bad input, the limit, the unknown id and the start-up errors are covered. Bad input is shown not to reach the catalog.
- **One run with a real client.** Claude Code was started with the config above and asked to search and then fetch publications. The server connected, the client called `search_programs` and then `get_program_publications` with valid arguments, and got structured results. The client noticed that `visa` takes one value and searched J-1 only. This run is a manual check, not part of CI.

## Security notes

- **Read-only by construction.** The tool functions only read the catalog loaded at start. There is no write path, no file access after start, no network call and no credential. The read-only marker on each tool is a hint for clients, not a guarantee: the protocol says clients must treat annotations from an untrusted server as untrusted. The guarantee is the code, and the tests that list exactly two read-only tools.
- **Validated input.** A query is 1 to 200 characters, other text fields 1 to 50, only letters, digits, spaces and `, . ' - / ( )`, and a text that is only spaces is rejected. `max_results` is 1 to 10. A rejected call is a tool error and never reaches the catalog.
- **Bounded output.** At most 10 programs per search. Publications per program are few in this catalog; a larger catalog would need its own cap.
- **Results are data.** The server returns catalog text unchanged and adds no instruction of its own. A client must still treat every tool result as untrusted text: whether a model obeys text inside a result is the client's concern, not something a server can prevent. The tool descriptions say that results are catalog data.
- **No real data.** Only the synthetic catalog is served.

## Known limits

- **stdio only.** No HTTP, no authentication, one client at a time. Streamable HTTP is part of the protocol and is not built here.
- **Keyword search only**, as in the agent: synonyms do not match, and the `visa` filter takes one value.
- **The agent does not use the server yet.** Running the agent against it and scoring that with the same answer key is a separate step.
- **The path dependency is heavy.** The server environment contains the agent's model libraries it never imports. A shared catalog package would remove that, at the cost of restructuring `agent/`.
- **SDK version.** Built and tested with `mcp` 2.3.0 (specification revision 2026-07-28). Older tutorials describe `FastMCP`, which this version renamed to `MCPServer`.
