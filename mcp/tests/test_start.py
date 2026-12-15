import shutil
import subprocess
import sys

import pytest

from mcp_server.server import DEFAULT_DATA_DIR

pytestmark = pytest.mark.anyio


async def test_lists_exactly_the_two_tools_each_read_only_with_schemas(client):
    tools = (await client.list_tools()).tools
    assert sorted(tool.name for tool in tools) == ["get_program_publications", "search_programs"]
    for tool in tools:
        assert tool.annotations.read_only_hint is True
        assert tool.input_schema["required"]
        assert tool.output_schema is not None


async def test_lists_no_prompts(client):
    assert (await client.list_prompts()).prompts == []


def run_server(data_dir):
    return subprocess.run(
        [sys.executable, "-m", "mcp_server", "--data-dir", str(data_dir)],
        input="",
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_missing_programs_file_stops_the_server_before_any_call(tmp_path):
    shutil.copy(DEFAULT_DATA_DIR / "program_publications.jsonl", tmp_path)
    result = run_server(tmp_path)
    assert result.returncode == 2
    assert "programs.jsonl" in result.stderr
    assert result.stdout == ""


def test_invalid_programs_file_names_the_file_and_line(tmp_path):
    (tmp_path / "programs.jsonl").write_text("{not json}\n")
    (tmp_path / "program_publications.jsonl").write_text("")
    result = run_server(tmp_path)
    assert result.returncode == 2
    assert "programs.jsonl" in result.stderr
    assert "line 1" in result.stderr
    assert result.stdout == ""


def test_closing_stdin_ends_a_healthy_server_quietly():
    result = run_server(DEFAULT_DATA_DIR)
    assert result.returncode == 0
    assert result.stdout == ""
