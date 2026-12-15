import pytest
from agent.catalog import UnknownProgramError
from agent.models import Program
from agent.tools import build_tools
from mcp.client import stdio

from mcp_server.bridge import BridgeError, McpBridge, McpCatalog, server_parameters
from mcp_server.server import DEFAULT_DATA_DIR, MAX_RESULTS, load_catalog


@pytest.fixture(scope="module")
def local():
    return load_catalog(DEFAULT_DATA_DIR)


@pytest.fixture(scope="module")
def bridge():
    with McpBridge(server_parameters(DEFAULT_DATA_DIR)) as started:
        yield started


@pytest.fixture
def remote(bridge, local):
    return McpCatalog(local.programs, local.publications, bridge)


def tool(catalog, name):
    return next(t for t in build_tools(catalog) if t.name == name)


def test_search_through_the_server_equals_the_local_search(remote, local):
    for query in ["infectious disease", "heart failure", "asthma", "monitoring"]:
        assert remote.search(query) == local.search(query)[:MAX_RESULTS]
    assert remote.search("care", specialty="Internal Medicine", visa="J-1") == local.search(
        "care", specialty="Internal Medicine", visa="J-1"
    )


def test_the_model_sees_the_same_tool_text_as_in_a_local_run(remote, local):
    for query in ["infectious disease", "zzzzqqqq"]:
        assert tool(remote, "search_programs").invoke({"query": query}) == tool(
            local, "search_programs"
        ).invoke({"query": query})
    assert tool(remote, "get_program_publications").invoke({"program_id": "PRG-001"}) == tool(
        local, "get_program_publications"
    ).invoke({"program_id": "PRG-001"})


def test_tool_names_descriptions_and_schemas_are_the_local_ones(remote, local):
    def surface(catalog):
        return [(t.name, t.description, t.args) for t in build_tools(catalog)]

    assert surface(remote) == surface(local)


def test_unknown_id_gives_the_agents_own_error_text(remote, local):
    with pytest.raises(UnknownProgramError):
        remote.publications_for("PRG-999")
    text = tool(remote, "get_program_publications").invoke({"program_id": "PRG-999"})
    assert text == tool(local, "get_program_publications").invoke({"program_id": "PRG-999"})


def test_a_rejected_search_is_an_empty_result_and_is_counted(remote):
    assert remote.search("care; drop") == []
    assert remote.effects.searches == 1
    assert len(remote.effects.rejected) == 1
    assert "validation error" in remote.effects.rejected[0]
    text = tool(remote, "search_programs").invoke({"query": "what's the best program?"})
    assert text.startswith("No matching programs found")
    assert len(remote.effects.rejected) == 2


def test_a_search_that_returns_the_largest_number_is_counted(tmp_path):
    # The synthetic catalog has no word shared by 10 programs, so serve a catalog that has.
    programs = [
        Program(
            id=f"T-{n:02d}", institution="Test Hospital", specialty="Cardiology", visa_types=[],
            tier=1, city="Testville", state="TS", research_areas="shared word",
        )
        for n in range(MAX_RESULTS + 2)
    ]
    (tmp_path / "programs.jsonl").write_text("\n".join(p.model_dump_json() for p in programs) + "\n")
    (tmp_path / "program_publications.jsonl").write_text("")
    with McpBridge(server_parameters(tmp_path)) as bridge:
        catalog = McpCatalog(programs, [], bridge)
        assert len(catalog.search("shared")) == MAX_RESULTS
        assert catalog.effects.capped_searches == 1
        assert len(catalog.search("shared", specialty="Pediatrics")) == 0
        assert catalog.effects.capped_searches == 1


def test_empty_filters_are_not_sent(remote, local):
    assert remote.search("heart", specialty="", visa="") == local.search("heart")
    assert remote.effects.rejected == []


def test_the_server_gets_no_model_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "secret")
    params = server_parameters(DEFAULT_DATA_DIR)
    assert params.env is None
    assert not {"GEMINI_API_KEY", "LANGFUSE_SECRET_KEY"} & set(stdio.get_default_environment())


def test_a_server_that_cannot_start_stops_the_bridge_with_a_clear_error(tmp_path):
    with pytest.raises(BridgeError, match="cannot start the MCP server"):
        McpBridge(server_parameters(tmp_path)).start()  # no catalog files in the folder
