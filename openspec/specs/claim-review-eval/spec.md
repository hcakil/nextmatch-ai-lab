# claim-review-eval Specification

## Purpose

Defines the hand-labeled claim key, the scoring of saved reviewer runs, and the scoring of supervised runs with the existing answer key.

## Requirements

### Requirement: Claim key
`data/synthetic/claim_cases.jsonl` SHALL hold one case per rationale with the candidate, the program, the source ids, the rationale, its origin (a saved agent run or constructed with an injected fault) and a hand-written label for every sentence. A case whose labeled sentences differ from the sentences of its rationale SHALL be refused. At least one sentence SHALL be marked `must_flag`: the `cand-009` visa sentence.

#### Scenario: Unlabeled sentence
- **WHEN** a rationale has a sentence with no label
- **THEN** loading the key fails and names the case and the sentence

### Requirement: Scoring of reviewer runs
`python -m evals review <claim_cases> <runs_dir>` SHALL score saved reviewer runs without a model call. It SHALL fail (exit 1) when a `must_flag` sentence is not flagged in a run, and SHALL report, per run and in total, the recall of flagged sentences among those labeled `partly` or `unsupported`, the false alarms among those labeled `supported`, and the agreement with the exact label. A usage problem (missing folder, a run for an unknown case) SHALL exit 2.

#### Scenario: Must-flag sentence missed
- **WHEN** a saved run marks the `cand-009` visa sentence `supported`
- **THEN** the command exits 1 and names the case

### Requirement: Supervised runs scored with the answer key
A saved supervised run SHALL be readable by the existing agent scoring, which SHALL score its recommendations against the answer key unchanged.

#### Scenario: Existing command
- **WHEN** `python -m evals agent` is run on a folder of supervised runs
- **THEN** it scores the first recommendation and the forbidden programs as for any agent run
