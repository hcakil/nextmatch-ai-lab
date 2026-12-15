import json

import pytest

pytestmark = pytest.mark.anyio


async def test_the_catalog_resource_is_listed(client):
    resources = (await client.list_resources()).resources
    assert [str(r.uri) for r in resources] == ["catalog://programs"]
    assert (await client.list_resource_templates()).resource_templates == []


async def test_reading_it_returns_every_program_with_the_search_fields(client, catalog):
    result = await client.read_resource("catalog://programs")
    programs = json.loads(result.contents[0].text)
    assert [p["id"] for p in programs] == [p.id for p in catalog.programs]
    assert all(
        set(p) == {"id", "institution", "specialty", "visa_types", "tier", "city", "state", "research_areas"}
        for p in programs
    )
