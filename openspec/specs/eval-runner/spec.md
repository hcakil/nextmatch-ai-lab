# eval-runner Specification

## Purpose
Defines how the harness is run over a dataset and reports results, so that a person reads a quick summary and CI can fail on fabricated citations.

## Requirements

### Requirement: Run over a dataset
The runner SHALL accept a path to a JSONL dataset and run every check on every record.

#### Scenario: Run on a valid dataset
- **WHEN** the runner is started with a valid dataset path
- **THEN** each record is checked and reported

#### Scenario: Dataset not found
- **WHEN** the path does not exist
- **THEN** the runner prints an error naming the path and exits with a non-zero code that is distinct from the grounding-failure exit code

### Requirement: Terminal report
The runner SHALL print one line per record containing the record id, the pass or fail status of each check, and the reason for each failure, followed by a summary count.

#### Scenario: Mixed results
- **WHEN** one of three records fails the length check
- **THEN** three lines are printed, the failing line shows the length reason, and the summary shows 2 of 3 records fully passing

### Requirement: JSON results file
The runner SHALL write a JSON file with, for each record, the id and every check result, plus summary totals. The output path SHALL be configurable.

#### Scenario: Results written
- **WHEN** a run completes
- **THEN** the JSON file exists and contains an entry for every record with all check results

### Requirement: Exit code policy
The runner MUST exit with code 1 if any grounding check fails. Length and tone failures SHALL be reported but MUST NOT change the exit code in v1. The runner SHALL exit with code 0 when no grounding check fails.

#### Scenario: Grounding failure
- **WHEN** at least one record fails the grounding check
- **THEN** the exit code is 1

#### Scenario: Only length or tone failures
- **WHEN** records fail only length or tone checks
- **THEN** the failures are reported and the exit code is 0

#### Scenario: Everything passes
- **WHEN** all checks pass on all records
- **THEN** the exit code is 0
