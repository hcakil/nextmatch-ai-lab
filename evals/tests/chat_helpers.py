"""Builders for chat-eval test data: plain dicts that tests write to files or validate."""

import json
from pathlib import Path

from agent_helpers import case_dict


def step(expect, missing=None, message="Hello"):
    item = {"message": message, "expect": expect}
    if missing:
        item["missing"] = missing
    return item


def chat_case(case_id="chat-a", answer_key="cand-001", turns=None) -> dict:
    turns = turns or [step("needs_info", "visa"), step("recommendations")]
    return {"id": case_id, "answer_key": answer_key, "turns": turns}


def saved_turn(status, recommended=(), missing=(), reply="A reply.") -> dict:
    return {
        "user": "A message.",
        "status": status,
        "missing": list(missing),
        "recommendations": [
            {"program_id": program, "rank": rank, "rationale": "Synthetic.", "source_ids": ["SYN-1001"]}
            for rank, program in enumerate(recommended, start=1)
        ],
        "tool_calls": [],
        "reply": reply,
    }


def transcript(case_id="chat-a", turns=None, model="gemini-2.5-flash", prompt_version="test0001") -> dict:
    turns = turns if turns is not None else [saved_turn("needs_info", missing=["visa"]), saved_turn("recommendations", ["PRG-001"])]
    return {"case_id": case_id, "model": model, "prompt_version": prompt_version, "code_version": "code0001", "turns": turns}


def key(acceptable=("PRG-001",), forbidden=("PRG-003",)) -> dict:
    return case_dict("cand-001", acceptable, forbidden)


def write_lines(path: Path, rows: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def write_transcripts(folder: Path, items: list[dict]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for item in items:
        (folder / f"{item['case_id']}.json").write_text(json.dumps(item), encoding="utf-8")
    return folder
