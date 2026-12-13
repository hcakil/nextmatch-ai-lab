# agent-eval-runner Specification

## Purpose

Defines how saved agent runs are scored over a set of cases and reported, so that a person reads a quick summary and CI can fail when the agent gives a wrong or forbidden answer.

## Requirements

### Requirement: Run over cases and saved runs
The runner SHALL accept a path to a cases file and a path to a folder of saved runs, and SHALL run every check on every saved run that has a case. The existing command that scores outreach drafts SHALL keep working unchanged.

#### Scenario: Valid inputs
- **WHEN** the runner is started with a valid cases file and a folder of saved runs
- **THEN** each saved run is checked against its case and reported

#### Scenario: A case without a saved run
- **WHEN** a case has no saved run in the folder
- **THEN** the report lists that case as missing a run, and the run counts as a failure

#### Scenario: Inputs not found
- **WHEN** a path does not exist
- **THEN** the runner prints an error naming the path and exits with a code that is distinct from the answer-failure exit code

#### Scenario: Draft scoring unchanged
- **WHEN** the existing command is started with a draft dataset
- **THEN** it behaves as before

### Requirement: Terminal report
The runner SHALL print one line per case containing the case id, the status of each check, and the reason for each failure, followed by a summary that gives the model name, the prompt version, and the number of passing runs per check.

#### Scenario: Mixed results
- **WHEN** one of three runs fails the tool-call check
- **THEN** three lines are printed, the failing line shows the tool-call reason, and the summary shows 2 of 3 passing for that check

### Requirement: JSON results file
The runner SHALL write a JSON file with, for each case, the id and every check result, plus the model name, the prompt version and per-check totals. The output path SHALL be configurable.

#### Scenario: Results written
- **WHEN** a run completes and an output path is given
- **THEN** the JSON file exists and contains an entry for every case with all check results

### Requirement: Exit code policy
The runner MUST exit with code 1 if any expected-program check or forbidden-program check fails, or if a case has no saved run. The other checks SHALL be reported but MUST NOT change the exit code in v1. The runner SHALL exit with code 0 when none of those failures occurs.

#### Scenario: Wrong answer
- **WHEN** at least one run fails the expected-program check
- **THEN** the exit code is 1

#### Scenario: Only behavior failures
- **WHEN** runs fail only the clean-output, search-first or tool-call checks
- **THEN** the failures are reported and the exit code is 0

#### Scenario: Everything passes
- **WHEN** all checks pass on all runs
- **THEN** the exit code is 0

#### Scenario: Usage error
- **WHEN** a file is missing, unreadable or invalid
- **THEN** the exit code is 2 and the message names the file and the field
