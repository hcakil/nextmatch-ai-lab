import pytest

pytestmark = pytest.mark.anyio


async def search(client, **arguments):
    return await client.call_tool("search_programs", arguments)


async def test_a_match_returns_programs_with_all_fields_best_match_first(client, catalog):
    result = await search(client, query="infectious disease")
    assert result.is_error is False
    programs = result.structured_content["programs"]
    assert programs[0]["id"] == "PRG-004"
    assert set(programs[0]) == {
        "id", "institution", "specialty", "visa_types", "tier", "city", "state", "research_areas",
    }
    assert [p["id"] for p in programs] == [p.id for p in catalog.search("infectious disease")][:5]
    assert result.structured_content["message"] == ""


async def test_the_text_content_holds_the_same_data_as_json(client):
    import json

    result = await search(client, query="infectious disease")
    assert json.loads(result.content[0].text) == result.structured_content


async def test_filters_keep_only_matching_programs(client):
    result = await search(client, query="care", specialty="Internal Medicine", visa="J-1")
    programs = result.structured_content["programs"]
    assert programs
    assert all(p["specialty"] == "Internal Medicine" and "J-1" in p["visa_types"] for p in programs)


async def test_no_match_gives_an_empty_list_and_a_description_not_an_instruction(client):
    result = await search(client, query="zzzzqqqq")
    assert result.is_error is False
    assert result.structured_content["programs"] == []
    message = result.structured_content["message"]
    assert message == "No program matched. The search matches words, not meaning."
    assert "try" not in message.lower()


async def test_the_limit_cuts_the_list(client, catalog):
    everything = catalog.search("care")
    assert len(everything) > 2
    result = await search(client, query="care", max_results=2)
    assert len(result.structured_content["programs"]) == 2


async def test_default_limit_is_five(client, catalog):
    query = "care"
    assert len(catalog.search(query)) > 5
    result = await search(client, query=query)
    assert len(result.structured_content["programs"]) == 5


@pytest.mark.parametrize(
    "arguments",
    [
        {"query": ""},
        {"query": "   "},
        {"query": "a" * 201},
        {"query": "care;drop"},
        {"query": "care", "specialty": ""},
        {"query": "care", "specialty": "x" * 51},
        {"query": "care", "visa": "J-1<script>"},
        {"query": "care", "max_results": 0},
        {"query": "care", "max_results": 11},
    ],
)
async def test_bad_input_is_a_tool_error(client, arguments):
    result = await search(client, **arguments)
    assert result.is_error is True


async def test_bad_input_never_reaches_the_catalog(catalog, monkeypatch):
    from mcp import Client

    from mcp_server.server import build_server

    calls = []
    monkeypatch.setattr(catalog, "search", lambda *a, **k: calls.append(a) or [])
    async with Client(build_server(catalog)) as client:
        await client.call_tool("search_programs", {"query": "x" * 201})
        await client.call_tool("search_programs", {"query": "   "})
    assert calls == []


async def test_the_longest_allowed_query_is_accepted(client):
    result = await search(client, query="a" * 200)
    assert result.is_error is False
