"""Run the agent's tool calls through the MCP server instead of in its own process.

`McpCatalog` is a `Catalog` whose `search` and `publications_for` ask the server. The
agent builds its two tools from a catalog, so the model sees the same tool names,
descriptions, schemas and result text as in a local run; only the place where the call
runs changes. Everything else a catalog does (the answer validation, the version hash)
stays local and reads the same files.
"""

import asyncio
import sys
import threading
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from pathlib import Path

from agent.catalog import Catalog, UnknownProgramError
from agent.models import Program, Publication
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.types import CallToolResult

from mcp_server.server import MAX_RESULTS

START_TIMEOUT = 60.0
CALL_TIMEOUT = 60.0
TOOLS = {"search_programs", "get_program_publications"}


class BridgeError(RuntimeError):
    """The server could not be started, or a call to it failed at the protocol level."""


def server_parameters(data_dir: Path) -> StdioServerParameters:
    """How to start the server. No `env` is given: the SDK then passes only a short list of
    safe variables (HOME, PATH and a few more), so the model key is never in the server's
    environment."""
    return StdioServerParameters(
        command=sys.executable, args=["-m", "mcp_server", "--data-dir", str(data_dir)]
    )


class McpBridge:
    """One open session with the server, callable from synchronous code.

    The agent's graph is synchronous and the MCP client is asynchronous, so the session
    lives in one task on a background event loop and calls are handed to that loop.
    """

    def __init__(self, params: StdioServerParameters):
        self._params = params
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, name="mcp-bridge", daemon=True)
        self._ready = threading.Event()
        self._stop: asyncio.Event | None = None
        self._client: Client | None = None
        self._error: BaseException | None = None

    def _run(self) -> None:
        self._loop.run_until_complete(self._session())

    async def _session(self) -> None:
        # Opened and closed in this one task, as the SDK's task groups require.
        self._stop = asyncio.Event()
        try:
            async with Client(self._params) as client:
                tools = {tool.name for tool in (await client.list_tools()).tools}
                if tools != TOOLS:
                    raise BridgeError(f"the server offers {sorted(tools)}, expected {sorted(TOOLS)}")
                self._client = client
                self._ready.set()
                await self._stop.wait()
        except BaseException as error:  # reported to start(), never lost
            self._error = error
        finally:
            self._ready.set()

    def start(self) -> None:
        self._thread.start()
        if not self._ready.wait(START_TIMEOUT) or self._client is None:
            self.close()
            reason = self._error or "no answer from the server"
            raise BridgeError(f"cannot start the MCP server: {reason}")

    def call_tool(self, name: str, arguments: dict) -> CallToolResult:
        assert self._client is not None, "start() first"
        future = asyncio.run_coroutine_threadsafe(self._client.call_tool(name, arguments), self._loop)
        try:
            return future.result(CALL_TIMEOUT)
        except FutureTimeout as error:
            future.cancel()
            raise BridgeError(f"no answer from the server to {name} within {CALL_TIMEOUT:.0f}s") from error
        except Exception as error:
            raise BridgeError(f"the call to {name} failed: {error}") from error

    def close(self) -> None:
        if self._stop is not None:
            self._loop.call_soon_threadsafe(self._stop.set)
        if self._thread.is_alive():
            self._thread.join(timeout=10)

    def __enter__(self) -> "McpBridge":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.close()


@dataclass
class ServerEffects:
    """What the server's own rules did to the calls of a run."""

    searches: int = 0
    capped_searches: int = 0  # returned the largest number the server allows; more may have matched
    rejected: list[str] = field(default_factory=list)  # the server's message for each rejected call


def _text(result: CallToolResult) -> str:
    return " ".join(getattr(block, "text", "") for block in result.content)


class McpCatalog(Catalog):
    def __init__(self, programs: list[Program], publications: list[Publication], bridge: McpBridge):
        super().__init__(programs, publications)
        self._bridge = bridge
        self.effects = ServerEffects()

    def search(self, query: str, specialty: str | None = None, visa: str | None = None) -> list[Program]:
        arguments: dict = {"query": query, "max_results": MAX_RESULTS}
        # A local search treats an empty filter as no filter, so an empty one is not sent.
        if specialty:
            arguments["specialty"] = specialty
        if visa:
            arguments["visa"] = visa
        result = self._bridge.call_tool("search_programs", arguments)
        self.effects.searches += 1
        if result.is_error:
            # The agent's tool turns a list into text and has no place for an error, so a
            # rejected search reaches the model as an empty result; the rejection is counted.
            self.effects.rejected.append(_text(result))
            return []
        programs = [Program.model_validate(item) for item in result.structured_content["programs"]]
        if len(programs) == MAX_RESULTS:
            self.effects.capped_searches += 1
        return programs

    def publications_for(self, program_id: str) -> list[Publication]:
        result = self._bridge.call_tool("get_program_publications", {"program_id": program_id})
        if result.is_error:
            self.effects.rejected.append(_text(result))
            # An unknown id, and an id the server's input rules refuse (no real id breaks
            # them), both give the agent's own unknown-id error.
            raise UnknownProgramError(program_id)
        return [Publication.model_validate(item) for item in result.structured_content["publications"]]
