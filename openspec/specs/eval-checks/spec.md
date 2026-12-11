# eval-checks Specification

## Purpose
Defines the rule-based quality checks that score an outreach draft, so that fabricated citations and off-target length or tone are detected automatically and repeatably.

## Requirements

### Requirement: Check result shape
Every check SHALL return a result with a check name, a pass or fail status, and a human-readable reason when the status is fail.

#### Scenario: Passing check
- **WHEN** a draft satisfies a check
- **THEN** the result has status pass

#### Scenario: Failing check
- **WHEN** a draft violates a check
- **THEN** the result has status fail and a reason that names what was violated

### Requirement: Grounding of citations
The grounding check SHALL fail a draft if it cites a publication that is not present in the record's publication entries. A citation is an author-year reference (for example "Rivera et al., 2021") or a PubMed-like identifier. A citation matches an entry when the first-author surname and year match, or when the identifier matches.

#### Scenario: All citations exist
- **WHEN** every citation in the draft matches a publication entry in the record
- **THEN** the grounding check passes

#### Scenario: Fabricated citation
- **WHEN** the draft cites "Okafor et al., 2019" and no publication entry has first author Okafor and year 2019
- **THEN** the grounding check fails and the reason names "Okafor et al., 2019"

#### Scenario: No citations
- **WHEN** the draft contains no citations
- **THEN** the grounding check passes

### Requirement: Draft length
The length check SHALL fail a draft whose word count is outside the record's expected word range.

#### Scenario: Within range
- **WHEN** the draft has 180 words and the range is 120 to 250
- **THEN** the length check passes

#### Scenario: Too long
- **WHEN** the draft has 300 words and the range is 120 to 250
- **THEN** the length check fails and the reason includes the actual and allowed word counts

### Requirement: Greeting
The tone check SHALL fail a draft that does not begin with the greeting the record expects.

#### Scenario: Expected greeting present
- **WHEN** the record expects "Dear Dr. Lindqvist," and the draft starts with it
- **THEN** the greeting check passes

#### Scenario: Greeting missing
- **WHEN** the draft starts with "Hey!"
- **THEN** the greeting check fails

### Requirement: Banned phrases
The tone check SHALL fail a draft that contains a phrase from the banned-phrase list, compared case-insensitively.

#### Scenario: Banned phrase found
- **WHEN** the draft contains "I am your biggest fan" and that phrase is banned
- **THEN** the tone check fails and the reason names the phrase

#### Scenario: No banned phrase
- **WHEN** the draft contains no banned phrase
- **THEN** the tone check passes

### Requirement: Deterministic and offline
Checks MUST be deterministic and MUST NOT call any network service.

#### Scenario: Repeated run
- **WHEN** the same record is checked twice
- **THEN** both runs return identical results
