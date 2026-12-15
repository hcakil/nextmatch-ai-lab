## Why

The MCP server offers the same two tools as the agent, but nothing has shown that an agent can use them through the protocol without its behavior changing. Until the Program Fit Agent runs against the server and is scored with the same answer key as before, "the tools are reusable" is a claim, not a result.

## What Changes

- Add a way to run the existing agent with its two tools served by the MCP server instead of called in the same process. The model sees the same tool names, descriptions, argument schemas and result text as before, so the only change is where the tool call is executed.
- Add a command in `mcp/` that runs one candidate (or a folder of candidates) this way and saves each run in the same format as before.
- Record 3 live runs of the 10 candidates through the server (`data/synthetic/agent_runs/mcp-1`, `mcp-2`, `mcp-3`) and score them with the existing eval harness and answer key.
- Report what differs from the 3 recorded runs made after the search limit (`limit-1` to `limit-3`), and count the cases where the server's limits changed what the model could do.
- README results: one more column group in the results table, with the honest reading.

## Capabilities

### New Capabilities
- `agent-mcp-run`: how the agent is run against the MCP server, what stays identical for the model, and what is recorded about the server's effect.

### Modified Capabilities
None. The agent, the eval harness and the server are not changed.

## Non-goals

- Changing the agent, its prompt, its graph, the eval harness or the server.
- Letting the model discover the server's own tool descriptions. That is a different experiment (a different instruction text), and it would not isolate the effect of the transport.
- Streamable HTTP, several servers, or an MCP client inside the agent package: the agent keeps no dependency on the MCP SDK.
- Replaying an MCP run in CI (a later, optional step).
- A claim about how good real recommendations are: the data is synthetic and the sample is small.

## Impact

- New code in `mcp/` (a small bridge and a command), tests, a README section.
- New data: 30 recorded runs under `data/synthetic/agent_runs/`.
- Live Gemini calls for the recording (the key is read from `agent/.env` as before and never printed). No new dependency.
- Root `README.md`, `mcp/README.md`, `docs/PROGRESS.md`.

## What the comparison can and cannot show

The server's tools are not byte-for-byte the local tools. Two differences are known before running anything:

- The server returns at most 10 programs per search (its limit). The local search returns every match. The bridge asks for 10; if a query matches more than 10, the model sees fewer programs than before.
- The server rejects text outside its character set and over its length limits. The local search accepts any text. A rejected search is shown to the model as an empty result (the agent's tools have no place for an error text) and counted as a tool call.

The change records how often each happened. If neither happened, the runs differ from `limit-1` to `limit-3` only by transport and by the usual run-to-run variation of the model; the earlier repeated runs show how large that variation is.
