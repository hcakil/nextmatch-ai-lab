## Why

The Program Fit Agent's two tools, a keyword search over a synthetic program catalog and a lookup of a program's publications, only exist inside the agent. Other clients (a coding assistant, a desktop assistant, another agent) cannot use them. The Model Context Protocol is the standard way to offer tools to such clients. A small read-only server over the same synthetic catalog shows the tools can be reused outside the agent, and gives a place to state, test and document what a tool server must guarantee (validated inputs, bounded results, no side effects).

## What Changes

- Add `mcp/`, a Python project with its own environment, that runs a local MCP server over stdio.
- The server offers two tools, `search_programs` and `get_program_publications`, with the same behavior as in the agent, plus the catalog as one read-only resource. It offers no prompts.
- Tool inputs are validated, results are bounded, an unknown program id is a tool error, and the server never writes to stdout except protocol messages.
- The server reuses the agent's catalog, loader and models (`agent.catalog`, `agent.loader`, `agent.models`) through a path dependency. Those modules import only pydantic and `rank-bm25`; the agent itself is not changed.
- Tests run a client against the server in the same process, with no network and no key. One manual test uses a real client.
- `mcp/README.md`, the root README and CI get the server.

## Capabilities

### New Capabilities
- `mcp-server`: what the local server offers (tools, one resource), how it validates and bounds its input and output, how it reports errors, and what it never does.

### Modified Capabilities
None.

## Non-goals

- Running the Program Fit Agent as a tool of the server. That would bring the model key and the model cost into the server.
- HTTP, authentication, deployment, or more than one client at a time. Streamable HTTP is part of the protocol; it is not part of this change.
- MCP prompts, resource subscriptions, sampling and other client features.
- Write tools of any kind.
- Running the agent against the server (planned as a separate change, scored with the same answer key).
- Real data, real keys, or any code from the production product.

## Impact

- New: `mcp/` (code, tests, README, own lock file), a CI job.
- `agent/`: no change.
- Root `README.md` and `docs/PROGRESS.md`.
- New dependency: the official `mcp` package (confirmed below), added to `mcp/` only, with explicit approval.

## Sources confirmed on 2026-12-13

- PyPI: `mcp` 2.3.0, released 2026-10-02, requires Python >=3.10 (checked on the PyPI JSON API).
- Specification revision 2026-07-28 defines two standard transports: stdio and Streamable HTTP (https://modelcontextprotocol.io/specification/2026-07-28/basic/transports).
- The current Python SDK builds a server with `MCPServer` (`from mcp.server import MCPServer`); `FastMCP` was renamed and importing `mcp.server.fastmcp` fails (https://py.sdk.modelcontextprotocol.io/migration/).
- Read by a web-fetch helper, not yet run by us (to be confirmed by running the first test in the implementation): the in-process `Client` for tests, tool annotations, the `ToolError` behavior, and how structured content fills both the structured and the text part.
