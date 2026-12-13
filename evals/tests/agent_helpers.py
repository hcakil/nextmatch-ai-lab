"""Builders for agent-eval test data: plain dicts that tests write to files or validate."""

import json
from pathlib import Path


def case_dict(candidate_id, acceptable, forbidden=(), max_tool_calls=6) -> dict:
    return {
        "id": candidate_id,
        "acceptable_programs": list(acceptable),
        "forbidden_programs": list(forbidden),
        "max_tool_calls": max_tool_calls,
    }


def run_dict(
    candidate_id,
    recommended=(),
    queries=("search",),
    rejected=(),
    model="gemini-2.5-flash",
    prompt_version="test0001",
) -> dict:
    return {
        "candidate_id": candidate_id,
        "model": model,
        "prompt_version": prompt_version,
        "result": {
            "recommendations": [
                {"program_id": program, "rank": rank, "rationale": "Synthetic.", "source_ids": [program]}
                for rank, program in enumerate(recommended, start=1)
            ],
            "rejected": [{"program_id": program, "reason": reason} for program, reason in rejected],
            "reason": None if recommended else "No match.",
            "tool_calls": [{"name": "search_programs", "args": {"query": query}} for query in queries],
        },
    }


def write_cases(path: Path, cases: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(case) for case in cases) + "\n", encoding="utf-8")
    return path


def write_runs(folder: Path, runs: list[dict]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for run in runs:
        (folder / f"{run['candidate_id']}.json").write_text(json.dumps(run), encoding="utf-8")
    return folder


# The five synthetic candidates, each with the case that states its right answer.
FIVE_CASES = [
    case_dict("cand-001", ["PRG-001"], forbidden=["PRG-003"]),
    case_dict("cand-002", ["PRG-005"]),
    case_dict("cand-003", []),
    case_dict("cand-004", ["PRG-001", "PRG-002"], forbidden=["PRG-005"]),
    case_dict("cand-005", [], forbidden=["PRG-001"]),
]


def five_good_runs() -> list[dict]:
    """One correct run per candidate, shaped like the live agent's answers."""
    return [
        run_dict("cand-001", ["PRG-001"], ["heart failure"]),
        run_dict("cand-002", ["PRG-005"], ["asthma", "pediatrics"]),
        run_dict("cand-003", [], ["dermatology"]),
        run_dict("cand-004", ["PRG-001", "PRG-002"], ["cardiac", "internal medicine"]),
        run_dict("cand-005", [], ["heart failure"]),
    ]
