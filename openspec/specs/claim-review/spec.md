# claim-review Specification

## Purpose

Defines the reviewer that gives each sentence of a recommendation's rationale a verdict against its evidence, the rules checked in code, and the supervisor graph that runs it after the Program Fit Agent.

## Requirements

### Requirement: Sentence-level review
The reviewer SHALL split the rationale of one recommendation into numbered sentences and return, for every sentence, a verdict of `supported`, `partly` or `unsupported`, a quote from the evidence it relied on, and a short reason. The evidence SHALL be the candidate's profile, the record of the recommended program, and the title and abstract of each publication the recommendation cites.

#### Scenario: One verdict per sentence
- **WHEN** a rationale has three sentences
- **THEN** the review has exactly three verdicts, numbered like the sentences

#### Scenario: A fact that does not follow
- **WHEN** a rationale says the program accepts J-1 visas "which fits your lack of visa needs" for a candidate who needs no visa
- **THEN** the sentence is not `supported`

### Requirement: Verdict rules checked in code
Code SHALL reject a review that has a missing, extra or repeated sentence number. A `supported` or `partly` verdict without a quote SHALL become `unsupported`. A quote that does not occur in the evidence (compared in lowercase with spaces collapsed) SHALL turn the verdict into `unsupported` and the original verdict SHALL be kept in the record. A recommendation SHALL be flagged when any sentence is not `supported`.

#### Scenario: Invented quote
- **WHEN** the model answers `supported` with a quote that is not in the evidence
- **THEN** the checked verdict is `unsupported` and the recommendation is flagged

#### Scenario: Missing sentence
- **WHEN** the model returns verdicts for sentences 1 and 3 of a three-sentence rationale
- **THEN** the review is rejected as invalid

### Requirement: Supervisor graph
A LangGraph supervisor SHALL run the Program Fit Agent (imported from `agent/`, not copied) and then the reviewer on each recommendation, and SHALL end. Routing SHALL be decided in code from the state. The recommendations of the supervised result SHALL be exactly those the agent returned. When the agent returns no recommendation, the reviewer SHALL NOT be called.

#### Scenario: Normal run
- **WHEN** the agent returns two recommendations
- **THEN** the result holds the same two recommendations and a review of each

#### Scenario: No match
- **WHEN** the agent returns no recommendation
- **THEN** the result has no review and the reviewer model is not called
