## ADDED Requirements

### Requirement: Bounded tool use
A run SHALL execute at most 6 tool calls. When the model asks for a tool call that would make the executed count exceed 6, the agent MUST NOT execute that call and MUST go on to the final structured answer, giving the model a note that the search limit was reached. Calls that were not executed SHALL NOT appear in the run trace. When a search finds no program, the tool result SHALL tell the model to try at most one or two other wordings and then to answer that no program fits.

#### Scenario: Run within the limit
- **WHEN** a scripted model makes three tool calls and then answers
- **THEN** all three calls are executed and appear in the trace, and no limit note is given

#### Scenario: Model keeps searching
- **WHEN** a scripted model asks for a search on every turn and never answers on its own
- **THEN** exactly 6 calls are executed, the trace holds 6 calls, and the run ends with a validated final answer

#### Scenario: A batch crosses the limit
- **WHEN** 5 calls are executed and the model asks for 2 more in one turn
- **THEN** neither of the 2 is executed, the trace holds 5 calls, and the run goes to the final answer

#### Scenario: Answer after the limit is still validated
- **WHEN** the run stops at the limit and the final answer names a program that is not in the catalog
- **THEN** that recommendation is rejected as in any other run

#### Scenario: Empty search result
- **WHEN** a search matches no program
- **THEN** the tool result says that no program matched, to try at most one or two other wordings, and to answer that no program fits if those also match nothing
