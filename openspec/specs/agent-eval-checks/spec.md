# agent-eval-checks Specification

## Purpose

Defines the rule-based checks that score one saved agent run against its case, so that a wrong answer, a forbidden answer, an invalid model output and unwanted tool behavior are detected automatically and repeatably.

## Requirements

### Requirement: Check result shape
Every agent check SHALL return a result with a check name, a pass or fail status, and a human-readable reason when the status is fail.

#### Scenario: Passing check
- **WHEN** a saved run satisfies a check
- **THEN** the result has status pass

#### Scenario: Failing check
- **WHEN** a saved run violates a check
- **THEN** the result has status fail and a reason that names what was violated

### Requirement: Expected first choice
The expected-program check SHALL pass when the recommendation ranked 1 is in the case's acceptable list. When the acceptable list is empty it SHALL pass only when the run has no recommendations.

#### Scenario: Acceptable first choice
- **WHEN** the acceptable list is `PRG-001` and `PRG-004` and the first recommendation is `PRG-004`
- **THEN** the check passes

#### Scenario: Wrong first choice
- **WHEN** the acceptable list is `PRG-001` and the first recommendation is `PRG-002`
- **THEN** the check fails and the reason names `PRG-002` and the acceptable programs

#### Scenario: No recommendation when one was expected
- **WHEN** the acceptable list is `PRG-001` and the run has no recommendations
- **THEN** the check fails and the reason says that nothing was recommended

#### Scenario: Recommendation when none was expected
- **WHEN** the acceptable list is empty and the run recommends `PRG-001`
- **THEN** the check fails and the reason names `PRG-001`

### Requirement: Forbidden programs
The forbidden-program check SHALL fail when any recommendation, at any rank, names a program in the case's forbidden list.

#### Scenario: Forbidden program at a lower rank
- **WHEN** `PRG-003` is forbidden and the run recommends it at rank 2
- **THEN** the check fails and the reason names `PRG-003`

#### Scenario: No forbidden program
- **WHEN** none of the recommended programs is forbidden
- **THEN** the check passes

### Requirement: Clean model output
The clean-output check SHALL fail when the run lists any recommendation rejected by the agent's own validation, because the model proposed something the rules do not allow.

#### Scenario: Rejected recommendation
- **WHEN** the run's rejected list names `PRG-999`
- **THEN** the check fails and the reason names `PRG-999` and the rejection reason

#### Scenario: Nothing rejected
- **WHEN** the rejected list is empty
- **THEN** the check passes

### Requirement: Search before answer
The search-first check SHALL fail when the run's first tool call is not a program search, including a run with no tool calls.

#### Scenario: Run without tool calls
- **WHEN** the run has no tool calls
- **THEN** the check fails and the reason says that the model answered without searching

#### Scenario: Search first
- **WHEN** the first tool call is the program search
- **THEN** the check passes

### Requirement: Tool-call budget
The tool-call check SHALL fail when the number of tool calls is greater than the case's maximum.

#### Scenario: Over the limit
- **WHEN** the maximum is 6 and the run made 11 tool calls
- **THEN** the check fails and the reason names both numbers

#### Scenario: Within the limit
- **WHEN** the run made 3 tool calls and the maximum is 6
- **THEN** the check passes
