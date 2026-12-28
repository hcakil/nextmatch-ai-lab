# chat-eval Specification

## Purpose

Defines the scripted chat conversations, the transcripts saved from a live run, the offline scoring of those transcripts in evals, and the one saved run that CI replays.

## Requirements

### Requirement: Scripted conversations
The repository SHALL hold 3 to 5 scripted conversations in `data/synthetic/chat_cases.jsonl`. Each SHALL have an id, the key of an existing case in `agent_cases.jsonl` whose acceptable and forbidden programs apply to its final recommendation, the ordered user messages, and for each turn the expected status. A case that is expected to ask for a missing field SHALL name the field. The cases SHALL include one that omits the visa need, one that omits the specialty, one that gives everything in the first message and then asks a follow-up, and one whose correct answer depends on the visa need.

#### Scenario: Valid case
- **WHEN** a case has an id, an answer-key id found in `agent_cases.jsonl`, user messages, and a status for every turn
- **THEN** it is loaded

#### Scenario: Unknown answer key
- **WHEN** a case names an answer-key id that is not in `agent_cases.jsonl`
- **THEN** loading fails with an error that names the case and the id

### Requirement: Saved transcripts
Running the scripted conversations SHALL save one transcript per case with the case id, the model name, the prompt version, the code version and, for every turn, the user message, the status, the missing fields, the validated recommendations and the reply. The transcript MUST contain only synthetic text and no credential.

#### Scenario: One case run
- **WHEN** a case is run and saved
- **THEN** the file holds every turn in order with the fields above

### Requirement: Offline scoring
`evals` SHALL offer a command that scores a folder of transcripts against the cases with no model call. A conversation SHALL fail a blocking check when a turn expected to ask for a missing field gives a recommendation or names a different field, when the first recommendation of the last recommending turn is not among the acceptable programs of the answer key (or a recommendation is given where the answer key accepts none), or when any recommendation in any turn is a forbidden program. A conversation SHALL be reported, without failing the build, when a turn's status differs from the one the case expects, or when a follow-up turn has an empty reply or the fixed "could not be checked" reply. The command SHALL exit with code 1 when a blocking check fails or a case has no transcript.

#### Scenario: Asked for the visa
- **WHEN** a transcript's turn 1 has status `needs_info` with the visa need missing, as the case expects
- **THEN** the ask check passes

#### Scenario: Recommended too early
- **WHEN** a transcript gives a recommendation on a turn that should ask for the visa need
- **THEN** the ask check fails and the exit code is 1

#### Scenario: Forbidden program
- **WHEN** any turn recommends a program on the forbidden list of the answer key
- **THEN** the forbidden check fails and the exit code is 1

#### Scenario: Missing transcript
- **WHEN** a case has no transcript in the folder
- **THEN** the report says so and the exit code is 1

### Requirement: One saved live run
One live run of the scripted conversations SHALL be saved under `data/synthetic/chat_runs/` and replayed by CI against the cases, with no model call and no key. The README SHALL state what that run shows and that four conversations cannot show how often the model misreads a message.

#### Scenario: CI replay
- **WHEN** CI runs the transcript scoring on the saved run
- **THEN** it scores the run with the committed cases and fails the build only on a blocking failure
