# agent-eval-cases Specification

## Purpose

Defines the case format that states what a correct answer looks like for a synthetic candidate, and the saved-run format that records what the agent answered, so that agent runs can be scored offline and repeatably.

## Requirements

### Requirement: Case structure
Each case SHALL contain a unique id that names a candidate file, the list of acceptable first-choice program ids, the list of forbidden program ids, and a maximum number of tool calls. An empty acceptable list SHALL mean that making no recommendation is the correct answer.

#### Scenario: Valid case is loaded
- **WHEN** a JSONL line has an id, both program lists and a maximum tool-call count with correct types
- **THEN** the case is loaded and available to the checks

#### Scenario: No-match case
- **WHEN** a case has an empty acceptable list
- **THEN** it is loaded and treated as a case where no recommendation is expected

#### Scenario: Overlapping lists
- **WHEN** a program id is in both the acceptable list and the forbidden list of one case
- **THEN** loading fails with an error that names the case id and the program id

### Requirement: Saved run structure
A saved run SHALL contain the candidate id, the model name, a prompt version, and the agent's result. The result SHALL contain the ranked recommendations (program id, rank, rationale, source ids), the recommendations rejected by the agent's validation, the reason for an empty list, and the ordered tool calls (name and arguments).

#### Scenario: Valid saved run is loaded
- **WHEN** a saved-run file has all required fields with correct types
- **THEN** it is loaded and available to the checks

#### Scenario: Saved run for an unknown case
- **WHEN** a saved run names a candidate id that has no case
- **THEN** the runner reports an error that names the file and the candidate id

### Requirement: Invalid files are rejected with a location
The loaders MUST reject a case or a saved run that is missing a required field or has a wrong type, and the error MUST name the file, and for the cases file the line, and the offending field. Duplicate case ids MUST be rejected.

#### Scenario: Missing field in a case
- **WHEN** a case line has no `forbidden_programs` field
- **THEN** loading fails with an error that names the file, the line number and the field `forbidden_programs`

#### Scenario: Missing field in a saved run
- **WHEN** a saved-run file has no `model` field
- **THEN** loading fails with an error that names the file and the field `model`

#### Scenario: Duplicate case id
- **WHEN** two cases share the same id
- **THEN** loading fails with an error that names the duplicated id

### Requirement: Synthetic data only
Case files and saved runs in the repository MUST contain only fictional candidates, programs and publications.

#### Scenario: Committed saved runs
- **WHEN** a saved run is added to `data/synthetic/`
- **THEN** it contains only ids and text that come from the synthetic catalog and candidate files
