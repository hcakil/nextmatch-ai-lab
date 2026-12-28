import json
from pathlib import Path

import pytest
from evals.claim_cli import main
from evals.claim_review import ClaimLoadError, load_key, score_run

KEY_ROWS = [
    {"id": "c1", "sentences": [{"sentence": "A.", "expected": "supported"}, {"sentence": "B.", "expected": "partly", "must_flag": True}]},
    {"id": "c2", "sentences": [{"sentence": "C.", "expected": "unsupported"}, {"sentence": "D.", "expected": "supported"}]},
]


def write_key(tmp_path, rows=KEY_ROWS):
    path = tmp_path / "key.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return path


def write_run(folder: Path, verdicts: dict[str, list[str]], rows=KEY_ROWS, drop=()):
    folder.mkdir(parents=True)
    for row in rows:
        if row["id"] in drop:
            continue
        sentences = [{"sentence": s["sentence"], "verdict": v} for s, v in zip(row["sentences"], verdicts[row["id"]])]
        (folder / f"{row['id']}.json").write_text(
            json.dumps({"case_id": row["id"], "model": "m", "prompt_version": "p", "sentences": sentences})
        )


GOOD = {"c1": ["supported", "partly"], "c2": ["unsupported", "supported"]}


def test_a_run_that_matches_the_key_scores_everything(tmp_path):
    write_run(tmp_path / "run", GOOD)
    score = score_run(load_key(write_key(tmp_path)), tmp_path / "run")
    assert (score.sentences, score.exact, score.bad_flagged, score.bad_labeled) == (4, 4, 2, 2)
    assert (score.false_alarms, score.supported_labeled, score.must_flag_missed) == (0, 2, [])


def test_flagging_counts_partly_and_unsupported_alike_and_exact_is_stricter(tmp_path):
    write_run(tmp_path / "run", {"c1": ["supported", "unsupported"], "c2": ["partly", "partly"]})
    score = score_run(load_key(write_key(tmp_path)), tmp_path / "run")
    assert score.bad_flagged == 2  # B (labeled partly, said unsupported) and C
    assert score.exact == 1  # only A matches
    assert score.false_alarms == 1  # D labeled supported, said partly


def test_a_must_flag_sentence_called_supported_is_reported(tmp_path):
    write_run(tmp_path / "run", {"c1": ["supported", "supported"], "c2": ["unsupported", "supported"]})
    score = score_run(load_key(write_key(tmp_path)), tmp_path / "run")
    assert score.must_flag_missed == ["c1: B."]


def test_exit_codes(tmp_path, capsys):
    key = write_key(tmp_path)
    write_run(tmp_path / "good", GOOD)
    assert main([str(key), str(tmp_path / "good")]) == 0
    write_run(tmp_path / "miss", {"c1": ["supported", "supported"], "c2": ["unsupported", "supported"]})
    assert main([str(key), str(tmp_path / "miss")]) == 1
    write_run(tmp_path / "short", GOOD, drop=("c2",))
    assert main([str(key), str(tmp_path / "short")]) == 1  # a case without a saved run
    assert "NO SAVED RUN: c2" in capsys.readouterr().out
    assert main([str(key), str(tmp_path / "nowhere")]) == 2
    assert main([str(tmp_path / "none.jsonl"), str(tmp_path / "good")]) == 2


def test_several_runs_are_scored_each_and_in_total(tmp_path, capsys):
    key = write_key(tmp_path)
    write_run(tmp_path / "r1", GOOD)
    write_run(tmp_path / "r2", GOOD)
    assert main([str(key), str(tmp_path / "r1"), str(tmp_path / "r2")]) == 0
    out = capsys.readouterr().out
    assert "r1" in out and "r2" in out and "all runs: flagged 4 of 4" in out


def test_a_run_of_another_version_of_the_key_is_a_usage_error(tmp_path):
    key = write_key(tmp_path)
    other = [{"id": "c1", "sentences": [{"sentence": "Changed.", "expected": "supported"}, {"sentence": "B.", "expected": "partly"}]}, KEY_ROWS[1]]
    write_run(tmp_path / "run", GOOD, rows=other)
    assert main([str(key), str(tmp_path / "run")]) == 2


def test_a_run_for_an_unknown_case_is_a_usage_error(tmp_path):
    write_run(tmp_path / "run", GOOD)
    key = write_key(tmp_path, KEY_ROWS[:1])
    with pytest.raises(ClaimLoadError, match="not in the key: c2"):
        score_run(load_key(key), tmp_path / "run")


def test_output_file_holds_the_scores(tmp_path):
    write_run(tmp_path / "run", GOOD)
    out = tmp_path / "scores.json"
    assert main([str(write_key(tmp_path)), str(tmp_path / "run"), "--output", str(out)]) == 0
    assert json.loads(out.read_text())["runs"][0]["exact"] == 4
