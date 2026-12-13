import json
import re

import pytest

from agent import cli, prompt
from agent.catalog import Catalog
from agent.loader import load_programs, load_publications
from agent.saving import CODE_MODULES, CodeVersionError, code_version, model_name, prompt_version
from tests.test_cli import candidate_file, data_dir, scripted_model  # noqa: F401  (fixtures)


@pytest.fixture
def catalog(data_dir):  # noqa: F811
    programs = load_programs(data_dir / "programs.jsonl")
    return Catalog(programs, load_publications(data_dir / "program_publications.jsonl", programs))


def test_save_writes_one_file_named_after_the_candidate(candidate_file, data_dir, tmp_path):  # noqa: F811
    runs = tmp_path / "runs"

    code = cli.main(
        [str(candidate_file), "--data-dir", str(data_dir), "--save", str(runs)],
        model=scripted_model(),
    )

    assert code == cli.EXIT_OK
    assert [path.name for path in runs.iterdir()] == ["cand.json"]  # the fixture file is cand.json


def test_the_saved_file_has_candidate_model_prompt_version_and_the_full_result(
    candidate_file, data_dir, tmp_path  # noqa: F811
):
    runs = tmp_path / "runs"
    cli.main(
        [str(candidate_file), "--data-dir", str(data_dir), "--save", str(runs)],
        model=scripted_model(),
    )

    saved = json.loads((runs / "cand.json").read_text(encoding="utf-8"))

    assert saved["candidate_id"] == "cand"
    assert saved["model"] == "ScriptedChatModel"  # the fake has no model name: its class name is used
    assert re.fullmatch(r"[0-9a-f]{8}", saved["prompt_version"])
    assert re.fullmatch(r"[0-9a-f]{8}", saved["code_version"])
    assert saved["code_version"] == code_version()
    first = saved["result"]["recommendations"][0]
    assert (first["program_id"], first["rank"], first["source_ids"]) == ("PRG-A", 1, ["PRG-A", "SYN-1"])
    assert saved["result"]["tool_calls"][0] == {"name": "search_programs", "args": {"query": "heart failure"}}
    assert saved["result"]["rejected"] == []


def test_without_save_no_file_is_written(candidate_file, data_dir, tmp_path):  # noqa: F811
    cli.main([str(candidate_file), "--data-dir", str(data_dir)], model=scripted_model())
    assert not (tmp_path / "runs").exists()
    assert sorted(path.name for path in tmp_path.iterdir()) == ["cand.json", "data"]


def test_a_failed_run_saves_nothing(candidate_file, data_dir, tmp_path):  # noqa: F811
    runs = tmp_path / "runs"
    model = scripted_model()
    model.final_answer = ValueError("bad structure")

    code = cli.main(
        [str(candidate_file), "--data-dir", str(data_dir), "--save", str(runs)], model=model
    )

    assert code == cli.EXIT_INVALID_MODEL_OUTPUT
    assert list(runs.iterdir()) == []


def test_a_save_path_that_cannot_be_made_is_a_usage_error_before_any_model_call(
    candidate_file, data_dir, tmp_path, capsys  # noqa: F811
):
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder", encoding="utf-8")
    model = scripted_model()

    code = cli.main(
        [str(candidate_file), "--data-dir", str(data_dir), "--save", str(blocker / "runs")],
        model=model,
    )

    assert code == cli.EXIT_USAGE
    assert "save folder" in capsys.readouterr().err
    assert model.position == 0


def test_the_prompt_version_is_stable_for_the_same_instructions(catalog):
    assert prompt_version(catalog) == prompt_version(catalog)


def test_editing_the_system_prompt_changes_the_version(catalog, monkeypatch):
    before = prompt_version(catalog)
    monkeypatch.setattr(prompt, "SYSTEM_PROMPT", prompt.SYSTEM_PROMPT + "\n9. A new rule.")
    assert prompt_version(catalog) != before


def test_editing_the_final_request_changes_the_version(catalog, monkeypatch):
    before = prompt_version(catalog)
    monkeypatch.setattr(prompt, "FINAL_REQUEST", prompt.FINAL_REQUEST + " Be brief.")
    assert prompt_version(catalog) != before


def test_the_model_name_comes_from_the_model_when_it_has_one():
    class Named:
        model = "gemini-2.5-flash"

    assert model_name(Named()) == "gemini-2.5-flash"


@pytest.fixture
def module(tmp_path):
    path = tmp_path / "module.py"
    path.write_text("def run(x):\n    # a comment\n    return x + 1\n", encoding="utf-8")
    return path


def test_the_code_version_covers_the_modules_that_shape_a_run():
    from agent import saving

    folder = saving.Path(saving.__file__).parent
    assert all((folder / name).is_file() for name in CODE_MODULES)


def test_the_code_version_is_stable_for_the_same_code(module):
    assert code_version([module]) == code_version([module])
    assert code_version() == code_version()


def test_editing_the_code_changes_the_code_version(module):
    before = code_version([module])
    module.write_text("def run(x):\n    # a comment\n    return x + 2\n", encoding="utf-8")
    assert code_version([module]) != before


def test_editing_only_comments_and_whitespace_does_not_change_the_code_version(module):
    before = code_version([module])
    module.write_text(
        "def run( x ):\n\n\n    # a different comment, and more of it\n    return x+1\n",
        encoding="utf-8",
    )
    assert code_version([module]) == before


def test_the_code_version_changes_when_the_prompt_version_does_not(catalog, module):
    before_prompt, before_code = prompt_version(catalog), code_version([module])
    module.write_text("def run(x):\n    return x * 3\n", encoding="utf-8")
    assert prompt_version(catalog) == before_prompt
    assert code_version([module]) != before_code


def test_a_module_that_cannot_be_parsed_fails_with_a_clear_error(module):
    module.write_text("def broken(:\n", encoding="utf-8")
    with pytest.raises(CodeVersionError, match="module.py"):
        code_version([module])


def test_a_missing_module_fails_with_a_clear_error(tmp_path):
    with pytest.raises(CodeVersionError, match="missing.py"):
        code_version([tmp_path / "missing.py"])
