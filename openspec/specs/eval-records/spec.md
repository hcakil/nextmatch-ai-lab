# eval-records Specification

## Purpose
Defines the synthetic record format the eval harness consumes, so that every scored draft comes with the context needed to check it and contains no real data.

## Requirements

### Requirement: Record structure
Each record SHALL contain a unique id, a synthetic candidate profile, a target faculty member, one or more publication entries, a ready-made outreach draft, and the expected properties used by the checks (word range and greeting).

#### Scenario: Valid record is loaded
- **WHEN** a JSONL line contains all required fields with correct types
- **THEN** the record is loaded and available to the checks

#### Scenario: Publication entry content
- **WHEN** a record is loaded
- **THEN** each publication entry exposes a PubMed-like identifier, title, authors, year, and abstract

### Requirement: JSONL storage
Records SHALL be stored one per line in JSONL files under `data/synthetic/`.

#### Scenario: Load a dataset file
- **WHEN** the harness is given a path to a JSONL file
- **THEN** every line is parsed into a record, in file order

### Requirement: Invalid records are rejected with a location
The system MUST reject a record that is missing a required field or has a wrong type, and the error MUST name the file line and the offending field.

#### Scenario: Missing field
- **WHEN** a line has no `draft` field
- **THEN** loading fails with an error that names the line number and the field `draft`

#### Scenario: Duplicate id
- **WHEN** two records in one file share the same id
- **THEN** loading fails with an error that names the duplicated id

### Requirement: Synthetic data only
Dataset files in the repository MUST contain only fictional people, institutions, and publications.

#### Scenario: Fictional content
- **WHEN** a dataset file is added to `data/synthetic/`
- **THEN** its candidates, faculty, and publications are fictional and contain no real email addresses
