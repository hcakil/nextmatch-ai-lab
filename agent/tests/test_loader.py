import json
from pathlib import Path

import pytest

from agent.loader import CatalogLoadError, load_programs, load_publications
from agent.models import Program


def program_dict(**overrides) -> dict:
    base = {
        "id": "PRG-001",
        "institution": "Fictional Northvale Medical Center",
        "specialty": "Internal Medicine",
        "visa_types": ["J-1", "H-1B"],
        "tier": 2,
        "city": "Northvale",
        "state": "NV",
        "research_areas": "heart failure outcomes and remote monitoring",
    }
    return {**base, **overrides}


def publication_dict(**overrides) -> dict:
    base = {
        "id": "SYN-1001",
        "title": "Remote monitoring in chronic heart failure",
        "authors": ["Lindqvist H", "Okoye N"],
        "year": 2022,
        "abstract": "A randomized trial of remote symptom monitoring.",
        "program_id": "PRG-001",
    }
    return {**base, **overrides}


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def test_valid_programs_load_in_file_order(tmp_path):
    path = write_jsonl(
        tmp_path / "programs.jsonl",
        [program_dict(id="PRG-001"), program_dict(id="PRG-002", visa_types=[])],
    )
    programs = load_programs(path)
    assert [p.id for p in programs] == ["PRG-001", "PRG-002"]
    assert programs[1].visa_types == []


def test_missing_field_names_file_line_and_field(tmp_path):
    bad = program_dict()
    del bad["specialty"]
    path = write_jsonl(tmp_path / "programs.jsonl", [program_dict(id="PRG-001"), bad])
    with pytest.raises(CatalogLoadError) as error:
        load_programs(path)
    message = str(error.value)
    assert "programs.jsonl" in message
    assert "line 2" in message
    assert "specialty" in message


def test_wrong_type_names_the_field(tmp_path):
    path = write_jsonl(tmp_path / "programs.jsonl", [program_dict(tier="high")])
    with pytest.raises(CatalogLoadError, match="tier"):
        load_programs(path)


def test_duplicate_id_names_the_id(tmp_path):
    path = write_jsonl(
        tmp_path / "programs.jsonl", [program_dict(id="PRG-001"), program_dict(id="PRG-001")]
    )
    with pytest.raises(CatalogLoadError, match="PRG-001"):
        load_programs(path)


def test_invalid_json_names_the_line(tmp_path):
    path = tmp_path / "programs.jsonl"
    path.write_text("{not json}\n", encoding="utf-8")
    with pytest.raises(CatalogLoadError, match="line 1"):
        load_programs(path)


def test_valid_publication_links_to_a_known_program(tmp_path):
    programs = [Program(**program_dict())]
    path = write_jsonl(tmp_path / "pubs.jsonl", [publication_dict()])
    publications = load_publications(path, programs)
    assert publications[0].program_id == "PRG-001"


def test_publication_with_unknown_program_names_both_ids(tmp_path):
    programs = [Program(**program_dict())]
    path = write_jsonl(tmp_path / "pubs.jsonl", [publication_dict(program_id="PRG-999")])
    with pytest.raises(CatalogLoadError) as error:
        load_publications(path, programs)
    assert "SYN-1001" in str(error.value)
    assert "PRG-999" in str(error.value)
