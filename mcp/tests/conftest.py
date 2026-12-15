import pytest
from mcp import Client

from mcp_server.server import DEFAULT_DATA_DIR, build_server, load_catalog


@pytest.fixture(scope="session")
def catalog():
    return load_catalog(DEFAULT_DATA_DIR)


@pytest.fixture
async def client(catalog):
    async with Client(build_server(catalog), raise_exceptions=True) as c:
        yield c


@pytest.fixture
def anyio_backend():
    return "asyncio"
