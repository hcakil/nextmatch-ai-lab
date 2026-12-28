"""Saved runs: a supervised run of one candidate, and a reviewer run of one claim case."""

import json
from pathlib import Path

from agent.catalog import Catalog
from agent.models import CandidateProfile, Recommendation
from agent.saving import model_name
from langchain_core.language_models.chat_models import BaseChatModel

from review.cases import ClaimCase
from review.reviewer import review_recommendation
from review.supervisor import SupervisedResult, run_supervised
from review.versions import code_version, prompt_version


def _write(folder: Path, name: str, data: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def save_supervised(folder: Path, candidate_id: str, model: BaseChatModel, catalog: Catalog, out: SupervisedResult) -> Path:
    """The agent's saved-run format (so `evals agent` reads it) plus a `review` field."""
    return _write(
        folder,
        candidate_id,
        {
            "candidate_id": candidate_id,
            "model": model_name(model),
            "prompt_version": prompt_version(catalog),
            "code_version": code_version(),
            "result": out.result.model_dump(mode="json"),
            "review": [item.model_dump(mode="json") for item in out.review],
        },
    )


def run_claim_case(case: ClaimCase, catalog: Catalog, model: BaseChatModel):
    """Review the rationale of a claim case exactly as the supervisor would."""
    recommendation = Recommendation(program_id=case.program_id, rank=1, rationale=case.rationale, source_ids=case.source_ids)
    return review_recommendation(recommendation, case.candidate, catalog, model)


def save_claim_run(folder: Path, case: ClaimCase, model: BaseChatModel, catalog: Catalog, review) -> Path:
    return _write(
        folder,
        case.id,
        {
            "case_id": case.id,
            "model": model_name(model),
            "prompt_version": prompt_version(catalog),
            "code_version": code_version(),
            "sentences": [item.model_dump(mode="json") for item in review.sentences],
        },
    )


__all__ = ["CandidateProfile", "run_supervised", "run_claim_case", "save_claim_run", "save_supervised"]
