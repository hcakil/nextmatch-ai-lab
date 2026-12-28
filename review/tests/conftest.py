from pathlib import Path

import pytest
from agent.catalog import Catalog
from agent.loader import load_programs, load_publications

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic"


@pytest.fixture(scope="session")
def catalog():
    programs = load_programs(DATA_DIR / "programs.jsonl")
    return Catalog(programs, load_publications(DATA_DIR / "program_publications.jsonl", programs))
