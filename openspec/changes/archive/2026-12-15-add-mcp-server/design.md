## Context

`agent/src/agent/catalog.py` holds the search (BM25 plus a word-overlap match, specialty and visa filters, unknown ids raise `UnknownProgramError`), `loader.py` loads the JSONL files with line-numbered errors, and `models.py` holds the pydantic `Program` and `Publication`. None of the three imports LangChain; `agent/__init__.py` is a docstring only. The agent's own tools wrap the same catalog as LangChain tools that return text. The catalog has 16 programs and 22 publications, all synthetic.

The official Python SDK (`mcp` 2.3.0, confirmed on PyPI) builds a server with `MCPServer`, validates tool arguments from type hints before the function runs, and derives an output schema from the return annotation. The specification revision is 2026-07-28; stdio is a standard transport. See the proposal for the sources and for what is not yet confirmed by running it.

## Goals / Non-Goals

**Goals:**
- A server that is small, read-only and easy to test without a network or a key.
- The guarantees of a tool server are written down and tested: validated input, bounded output, errors as tool errors, nothing but protocol on stdout.

**Non-Goals:**
- The agent as a tool, HTTP, auth, prompts, write tools (see the proposal).

## Decisions

**Wrap the catalog, not the agent's LangChain tools.** The server calls `Catalog.search` and `Catalog.publications_for` directly and returns pydantic models. The agent's tools return text built for a model to read; a protocol client is better served by structured data. Alternative: call the agent's tools and return their text; rejected because it would drag LangChain into the server and give clients unstructured text.

**`mcp/` is its own uv project and reaches the catalog through a path dependency on `agent/`.** No code is copied, and the server and the agent search the same way by construction. Cost: `uv sync` in `mcp/` installs the agent's declared dependencies too (LangGraph, the Gemini client, Langfuse) although the server never imports them. Alternatives: a shared catalog package (a bigger refactor of a working project, for the sake of a smaller environment) or copying the three modules (two copies to keep in step; rejected by the "no copied code" rule). If the path dependency does not resolve with `uv sync --locked` in CI, the first task finds out and this decision is revisited before more code is written.

**Results are the existing pydantic models inside two small result wrappers.** `search_programs` returns a result with a list of `Program` and a short `message` field (empty when programs were found); `get_program_publications` returns a list of `Publication` inside a result. The declared return types are the output schema. The SDK also renders a model as JSON text in the content, which satisfies the "SHOULD also return the serialized JSON in a text block" rule of the specification; the first test confirms that.

**The no-match message describes and does not instruct.** The agent's empty-search text tells the model to try another wording and then stop, which is guidance for one specific agent. A server cannot know its client, and the specification's guidance on untrusted tool output applies in both directions: the server should not put instructions into results. The message says that no program matched and that the search matches words, not meaning. The agent's stop rule stays in the agent.

This differs from the agent's own empty-search message on purpose: that message is written for one known client (it tells the model to retry once or twice and then stop), while this server has unknown clients and only reports what happened.

**Validation by types, so the SDK rejects bad input before the function runs.** Strings use `Annotated[str, Field(min_length=1, max_length=...)]` with a pattern for the allowed characters; the result limit is an `int` with bounds. A query that is only spaces is rejected by stripping before the length check (a validator, not trust in the pattern alone). Each rejected call is a tool error, as the SDK reports invalid arguments. The visa type is not checked against a list: `O-1` is a valid thing to ask about and simply matches no program, which is what the agent's data already shows.

**An unknown program id raises `ToolError` with a message that names the id.** The specification separates protocol errors from tool execution errors; an unknown id is a normal outcome the client should see and can react to, so it is a tool error. Any other exception reaches the client only as a generic message, with the detail in the server log on stderr.

**Result size is bounded by a limit parameter.** The catalog search returns all matches; the tool slices to the requested maximum (default 5, at most 10). Publications are few per program; if a larger catalog needs it, a cap is added then.

**The catalog resource is one fixed URI that lists every program.** Read-only by construction (a function that returns data; no write path exists). The specification has no read-only flag for resources, so "read-only" here is a property of the server code, not of a protocol field.

**Tool annotations mark both tools read-only, and the specification says to treat them as hints.** Clients must not trust annotations from untrusted servers; they are documentation, not security. The real guarantee is that the code has no write path, which a test checks by listing the tools and by the absence of any file or network call in the tool functions.

**Data folder is an argument.** `python -m mcp_server --data-dir ...` with the repository's `data/synthetic` as the default. A missing or invalid file stops the server at start with the loader's error, which already names the file and line. The package is called `mcp_server` so it does not shadow the SDK's `mcp`.

**Tests call the server through the SDK's in-process `Client`,** with no subprocess and no network, for every tool, every error case and the resource. One manual test with a real client (Claude Code registers a stdio server with `claude mcp add <name> -- <command>`) is recorded in the README with a screenshot that shows no account details.

## Risks / Trade-offs

- [The path dependency pulls the agent's model libraries into the server environment] → Accepted for v1, checked first in CI; the alternative is a shared package.
- [SDK v2 is new and older tutorials describe `FastMCP`] → The version is pinned to a range (`mcp>=2.3,<3`), the docs used are the v2 ones, and the first test confirms the calls the design relies on (`MCPServer`, `Client`, `ToolError`, structured content).
- [Facts read by a helper but not yet run by us] → Listed in the proposal; if one is wrong the design changes before the tool code is written, not after.
- [Prompt injection through catalog text] → The catalog is synthetic and ours, so the risk here is low, but the server is written as if it were not: it returns text as data, adds no instruction, and the tool descriptions say so. The README says that a client must treat results as untrusted whatever the server does.
- [A path with characters that are not allowed cannot be searched] → The character set is narrow on purpose; a legitimate specialty name that needs another character is a later, deliberate change.

## Open Questions

- Whether stdio in a real client needs extra setup for `uv` (an absolute path to `uv`, a working directory). Answered in the manual test and written in the README.
- Whether the agent should later run against this server (planned as the next change, scored with the same answer key).
