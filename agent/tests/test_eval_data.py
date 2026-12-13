"""The agent and the eval harness share data/synthetic/: every candidate needs a case and back."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic"


def candidate_ids() -> set[str]:
    return {path.stem for path in (DATA_DIR / "candidates").glob("*.json")}


def case_ids() -> list[str]:
    lines = (DATA_DIR / "agent_cases.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line)["id"] for line in lines if line.strip()]


def test_every_candidate_file_has_a_case():
    missing = candidate_ids() - set(case_ids())
    assert not missing, f"candidates without a case in agent_cases.jsonl: {sorted(missing)}"


def test_every_case_names_an_existing_candidate_file():
    unknown = set(case_ids()) - candidate_ids()
    assert not unknown, f"cases without a candidate file: {sorted(unknown)}"


def test_case_ids_are_unique():
    ids = case_ids()
    assert len(ids) == len(set(ids))
