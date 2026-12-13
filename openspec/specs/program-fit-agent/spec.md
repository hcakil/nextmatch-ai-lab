# program-fit-agent Specification

## Purpose

Defines the Program Fit Agent: what candidate input it accepts and the structured, source-cited ranked list of programs it returns, so that each recommendation can be checked by another program, such as the eval harness.

## Requirements

### Requirement: Candidate input
The agent SHALL accept a synthetic candidate profile with a target specialty, a research summary, and a visa need, and MAY accept optional preferences (for example a state). Missing required fields MUST be rejected before any model call.

#### Scenario: Valid profile
- **WHEN** a profile with specialty, research summary, and visa need is given
- **THEN** the agent starts and returns a recommendation result

#### Scenario: Missing specialty
- **WHEN** a profile has no target specialty
- **THEN** the agent fails with an error that names the field `target_specialty` and makes no model call

### Requirement: Structured ranked output
The agent SHALL return a result that is a ranked list of recommendations. Each recommendation MUST contain a program id, a rank, a rationale, and a non-empty list of source ids. Ranks MUST start at 1 and have no gaps or duplicates.

#### Scenario: Valid result
- **WHEN** the agent finishes
- **THEN** the result validates against the output structure and every recommendation has a program id, a rank, a rationale, and at least one source id

#### Scenario: Malformed model output
- **WHEN** the model's final answer does not fit the output structure
- **THEN** the agent fails with an error that says the output was invalid, and does not return a partial result as if it were valid

### Requirement: Recommendations come from the catalog
Every recommended program id MUST exist in the catalog, and every source id MUST be the id of a catalog program or of a publication linked to the recommended program.

#### Scenario: Unknown program recommended
- **WHEN** the model returns a program id that is not in the catalog
- **THEN** the agent rejects that recommendation, and the result does not contain it

#### Scenario: Source not linked to the program
- **WHEN** a recommendation cites a publication id linked to a different program
- **THEN** that source id is reported as invalid and the recommendation is not returned as valid

### Requirement: Visa need is respected
The agent MUST NOT recommend a program whose accepted visa types do not include the candidate's visa need, when the candidate has one.

#### Scenario: Visa mismatch
- **WHEN** the candidate needs `J-1` and a program does not accept `J-1`
- **THEN** that program is not in the result

### Requirement: Tool use is visible
The agent SHALL expose which tools it called, with their arguments, for each run, so that a reader can see what the recommendation was based on.

#### Scenario: Run trace
- **WHEN** a run finishes
- **THEN** the result includes the ordered list of tool calls, each with the tool name and its arguments

### Requirement: No match is an honest answer
When no program in the catalog fits the candidate, the agent SHALL return an empty ranked list and a reason, and MUST NOT invent a program.

#### Scenario: Specialty not in the catalog
- **WHEN** the candidate's specialty has no program in the catalog
- **THEN** the result has an empty list of recommendations and a reason that says no program matched

### Requirement: Runs on synthetic data and a secret-free repository
The agent SHALL read only the synthetic catalog and publications, and its model credentials MUST come from the environment, never from a file in the repository.

#### Scenario: Missing credentials
- **WHEN** the model API key is not set in the environment
- **THEN** the agent stops with a clear error before any request, and no key value is printed

### Requirement: Runs can be saved with their metadata
The agent command SHALL be able to save a run as one file that contains the candidate id, the model name, a prompt version, a code version, and the full result. The prompt version MUST change whenever the text sent to the model as instructions changes, and the code version MUST change whenever the code of the modules that decide how a run behaves changes, in both cases without a person having to update it by hand. Edits to comments and whitespace in those modules MUST NOT change the code version.

#### Scenario: Save a run
- **WHEN** the agent is run on a candidate file with a save folder
- **THEN** a file is written in that folder that contains the candidate id, the model name, the prompt version, the code version and the result

#### Scenario: Prompt version follows the prompt
- **WHEN** the agent's instruction text is edited
- **THEN** the prompt version of the next saved run differs from the previous one

#### Scenario: Code version follows the code
- **WHEN** the source of one of the modules that decide how a run behaves, such as the graph or the tools, is edited and the instruction text is not
- **THEN** the code version of the next saved run differs from the previous one and the prompt version is the same

#### Scenario: Code version is stable
- **WHEN** nothing in those modules has changed between two runs
- **THEN** both saved runs carry the same code version

#### Scenario: Comments and whitespace do not count
- **WHEN** only comments or whitespace in one of those modules are edited
- **THEN** the code version of the next saved run is the same as before

#### Scenario: No save requested
- **WHEN** the agent is run without a save folder
- **THEN** no file is written

#### Scenario: Failed run is not saved
- **WHEN** a run stops with an error
- **THEN** no saved-run file is written for it

### Requirement: Optional tracing
The agent command SHALL accept a flag that sends the run to Langfuse as a trace, with the candidate id and the prompt version as tags. The trace SHALL be sent only when the flag is given. When the flag is given and the Langfuse credentials are not set in the environment, the command MUST stop with a clear error before any model call, and MUST NOT print any credential value. Pending traces SHALL be sent before the command exits.

#### Scenario: Run with tracing
- **WHEN** the agent is run on a candidate file with the trace flag and valid credentials
- **THEN** the run is recorded as a trace that carries the candidate id and the prompt version as tags, and the result is the same as without the flag

#### Scenario: Run without the flag
- **WHEN** the agent is run without the trace flag
- **THEN** no request is made to Langfuse

#### Scenario: Missing Langfuse credentials
- **WHEN** the trace flag is given and a Langfuse credential is not set
- **THEN** the command exits with a usage error that names the missing variable, makes no model call, and prints no credential value

#### Scenario: Tracing does not change the result
- **WHEN** the same scripted model answers a run with and without the trace flag
- **THEN** the recommendations, rejected list and tool calls are identical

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
