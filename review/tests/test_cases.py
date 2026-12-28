import json

import pytest
from review.cases import CaseFileError, load_cases

from .conftest import DATA_DIR

KEY = DATA_DIR / "claim_cases.jsonl"


def test_the_real_key_loads_and_every_sentence_is_labeled():
    cases = load_cases(KEY)
    assert len(cases) >= 20
    assert {s.expected for case in cases for s in case.sentences} == {"supported", "partly", "unsupported"}


def test_the_key_names_the_cand_009_visa_sentence_as_must_flag():
    must = [(c.id, s.sentence) for c in load_cases(KEY) for s in c.sentences if s.must_flag]
    assert any("fits your lack of visa needs" in sentence for _id, sentence in must)
    assert all(s.expected != "supported" for c in load_cases(KEY) for s in c.sentences if s.must_flag)


def test_every_case_names_a_real_program_and_its_sources_are_ids_of_that_program(catalog):
    for case in load_cases(KEY):
        program = catalog.get_program(case.program_id)
        own = {program.id} | {p.id for p in catalog.publications_for(program.id)}
        assert set(case.source_ids) <= own, case.id


def test_constructed_cases_say_so_and_saved_cases_name_their_run():
    origins = {c.origin.split(":")[0] for c in load_cases(KEY)}
    assert origins == {"constructed", "saved-run"}


def row(**changes):
    base = json.loads(KEY.read_text().splitlines()[0])
    base.update(changes)
    return base


def write(tmp_path, *rows):
    path = tmp_path / "cases.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return path


def test_an_unlabeled_sentence_is_refused_with_the_sentence(tmp_path):
    case = row(rationale=row()["rationale"] + " An extra sentence.")
    with pytest.raises(CaseFileError, match="unlabeled sentence: 'An extra sentence.'"):
        load_cases(write(tmp_path, case))


def test_a_label_for_a_sentence_that_is_not_there_is_refused(tmp_path):
    case = row()
    case["sentences"] = case["sentences"] + [{"sentence": "Not in the rationale.", "expected": "supported"}]
    with pytest.raises(CaseFileError, match="not in the rationale"):
        load_cases(write(tmp_path, case))


def test_duplicate_ids_bad_labels_and_bad_json_name_the_line(tmp_path):
    with pytest.raises(CaseFileError, match=r":2: duplicate id"):
        load_cases(write(tmp_path, row(), row()))
    bad = row()
    bad["sentences"][0]["expected"] = "maybe"
    with pytest.raises(CaseFileError, match=r":1: .*expected"):
        load_cases(write(tmp_path, bad))
    path = tmp_path / "x.jsonl"
    path.write_text("{not json\n")
    with pytest.raises(CaseFileError, match="invalid JSON"):
        load_cases(path)
