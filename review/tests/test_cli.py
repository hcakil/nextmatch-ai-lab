import json

from agent.models import ModelAnswer, RecommendationDraft
from review.cli import main
from review.models import ReviewDraft, SentenceVerdict

from .conftest import DATA_DIR
from .fakes import ScriptedModel


def draft(count):
    return ReviewDraft(verdicts=[SentenceVerdict(number=n, verdict="unsupported", reason="no") for n in range(1, count + 1)])


def test_claims_saves_one_file_per_case(tmp_path):
    cases = tmp_path / "cases.jsonl"
    rows = [json.loads(line) for line in (DATA_DIR / "claim_cases.jsonl").read_text().splitlines()[:2]]
    cases.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    model = ScriptedModel(drafts=[draft(len(r["sentences"])) for r in rows])
    assert main(["claims", str(cases), "--save", str(tmp_path / "out")], model=model) == 0
    saved = json.loads((tmp_path / "out" / f"{rows[0]['id']}.json").read_text())
    assert saved["case_id"] == rows[0]["id"]
    assert [s["verdict"] for s in saved["sentences"]] == ["unsupported"] * len(rows[0]["sentences"])
    assert saved["prompt_version"] and saved["code_version"]


def test_a_failed_case_is_not_saved_and_the_run_goes_on(tmp_path):
    cases = tmp_path / "cases.jsonl"
    rows = [json.loads(line) for line in (DATA_DIR / "claim_cases.jsonl").read_text().splitlines()[:2]]
    cases.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    model = ScriptedModel(drafts=[ConnectionError("down"), draft(len(rows[1]["sentences"]))])
    assert main(["claims", str(cases), "--save", str(tmp_path / "out")], model=model) == 1
    assert [p.name for p in (tmp_path / "out").glob("*.json")] == [f"{rows[1]['id']}.json"]


def test_run_saves_the_agents_format_plus_the_review(tmp_path):
    folder = tmp_path / "cands"
    folder.mkdir()
    (folder / "cand-001.json").write_text((DATA_DIR / "candidates" / "cand-001.json").read_text())
    answer = ModelAnswer(recommendations=[RecommendationDraft(program_id="PRG-001", rationale="Heart failure outcomes.", source_ids=["PRG-001"])])
    model = ScriptedModel(answer=answer, drafts=[draft(1)])
    assert main(["run", str(folder), "--save", str(tmp_path / "out")], model=model) == 0
    saved = json.loads((tmp_path / "out" / "cand-001.json").read_text())
    assert saved["candidate_id"] == "cand-001"
    assert saved["result"]["recommendations"][0]["program_id"] == "PRG-001"
    assert saved["review"][0]["sentences"][0]["verdict"] == "unsupported"


def test_usage_errors_exit_2_before_any_model_call(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    model = ScriptedModel()
    assert main(["claims", str(tmp_path / "missing.jsonl"), "--save", str(tmp_path / "o")], model=model) == 2
    assert main(["run", str(tmp_path), "--save", str(tmp_path / "o")], model=model) == 2  # no candidate files
    assert "error:" in capsys.readouterr().err
    assert model.review_calls == 0
