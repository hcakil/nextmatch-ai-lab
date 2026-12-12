# program-catalog Specification

## Purpose

Defines the synthetic program catalog and publication data the Program Fit Agent searches, how it is loaded and validated, and how it is searched by keyword, so that agent behavior can be tested against known data.

## Requirements

### Requirement: Program entry structure
Each program entry SHALL contain a unique id, an institution name, a specialty, the visa types it accepts, a tier, a city and state, and a short description of its research areas.

#### Scenario: Valid program is loaded
- **WHEN** a JSONL line contains all required program fields with correct types
- **THEN** the program is loaded and available for search

#### Scenario: Visa types
- **WHEN** a program is loaded
- **THEN** its accepted visa types are available as a list (for example `J-1` and `H-1B`), and the list may be empty

### Requirement: Publication entry structure
Each publication entry SHALL contain a unique id, a title, a list of authors, a year, an abstract, and the id of the program it is linked to.

#### Scenario: Publication is linked to a program
- **WHEN** a publication is loaded
- **THEN** its program id names a program that exists in the catalog

#### Scenario: Publication points to an unknown program
- **WHEN** a publication names a program id that is not in the catalog
- **THEN** loading fails with an error that names the publication id and the unknown program id

### Requirement: JSONL storage
The catalog and the publications SHALL be stored one entry per line in JSONL files under `data/synthetic/`.

#### Scenario: Load the catalog
- **WHEN** the loader is given the program file and the publication file
- **THEN** every line is parsed into an entry, in file order

### Requirement: Invalid entries are rejected with a location
The loader MUST reject an entry that is missing a required field or has a wrong type, and the error MUST name the file, the line, and the offending field. It MUST also reject duplicate ids within one file.

#### Scenario: Missing field
- **WHEN** a program line has no `specialty` field
- **THEN** loading fails with an error that names the file, the line number, and the field `specialty`

#### Scenario: Duplicate id
- **WHEN** two programs share the same id
- **THEN** loading fails with an error that names the duplicated id

### Requirement: Keyword search over programs
The catalog search SHALL accept a text query and optional filters (specialty, visa type) and return only programs that match at least one query term, ranked from best to worst match. It MUST NOT return a program that shares no word with the query.

#### Scenario: Matching program is returned
- **WHEN** the query is "heart failure" and one program's research areas mention heart failure
- **THEN** that program is in the result and ranked above programs that match less

#### Scenario: No match
- **WHEN** the query terms appear in no program
- **THEN** the result is empty, not a list of unrelated programs

#### Scenario: Word forms match
- **WHEN** the query is "monitor" and a program's research areas mention "monitoring"
- **THEN** that program is in the result

#### Scenario: Synonyms are not matched
- **WHEN** the query is "cardiac" and no program's text contains a form of that word
- **THEN** the result is empty, even if a program mentions "heart"

#### Scenario: Visa filter
- **WHEN** a visa type filter is given
- **THEN** every returned program lists that visa type among its accepted visa types

### Requirement: Publication lookup by program
The system SHALL return the publications linked to a given program id.

#### Scenario: Program with publications
- **WHEN** the lookup is called for a program that has two linked publications
- **THEN** both publications are returned with their ids, titles, authors, years, and abstracts

#### Scenario: Unknown program id
- **WHEN** the lookup is called with an id that is not in the catalog
- **THEN** the result is an explicit "unknown program" error, not an empty list

### Requirement: Synthetic data only
Catalog and publication files in the repository MUST contain only fictional institutions, people, and publications.

#### Scenario: Fictional content
- **WHEN** a catalog file is added to `data/synthetic/`
- **THEN** it contains no real institution names, real people, real publications, or real email addresses
