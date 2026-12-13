## MODIFIED Requirements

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
