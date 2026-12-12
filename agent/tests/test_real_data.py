"""Checks on the committed synthetic data, so a bad edit to it fails CI."""

import json
from pathlib import Path

import pytest

from agent.loader import load_programs, load_publications
from agent.models import CandidateProfile

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic"
CANDIDATE_FILES = sorted((DATA_DIR / "candidates").glob("*.json"))


@pytest.fixture(scope="module")
def programs():
    return load_programs(DATA_DIR / "programs.jsonl")


def test_the_committed_catalog_loads(programs):
    publications = load_publications(DATA_DIR / "program_publications.jsonl", programs)
    assert programs
    assert publications


def test_every_program_has_at_least_one_publication(programs):
    publications = load_publications(DATA_DIR / "program_publications.jsonl", programs)
    linked = {pub.program_id for pub in publications}
    assert {p.id for p in programs} <= linked


def test_the_catalog_covers_the_cases_the_agent_is_tested_on(programs):
    specialties = {p.specialty for p in programs}
    assert "Dermatology" not in specialties  # cand-003 relies on a specialty with no program
    all_visas = {visa for p in programs for visa in p.visa_types}
    assert "O-1" not in all_visas  # cand-005 relies on a visa no program accepts
    assert {"J-1", "H-1B"} <= all_visas
    assert any(not p.visa_types for p in programs)


def test_candidate_files_exist_and_are_valid():
    assert CANDIDATE_FILES
    for path in CANDIDATE_FILES:
        CandidateProfile.model_validate_json(path.read_text(encoding="utf-8"))


def test_synthetic_files_name_only_fictional_institutions_and_hold_no_contacts(programs):
    assert all(p.institution.startswith("Fictional ") for p in programs)
    for path in [
        DATA_DIR / "programs.jsonl",
        DATA_DIR / "program_publications.jsonl",
        *CANDIDATE_FILES,
    ]:
        text = path.read_text(encoding="utf-8").lower()
        assert "@" not in text, f"{path.name} contains an @"
        assert "http" not in text, f"{path.name} contains a link"
        assert "www." not in text, f"{path.name} contains a link"


def test_candidate_files_are_plain_json_objects():
    for path in CANDIDATE_FILES:
        assert isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
