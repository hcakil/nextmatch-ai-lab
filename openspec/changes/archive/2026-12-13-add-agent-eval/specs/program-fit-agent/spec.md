## ADDED Requirements

### Requirement: Runs can be saved with their metadata
The agent command SHALL be able to save a run as one file that contains the candidate id, the model name, a prompt version, and the full result. The prompt version MUST change whenever the text sent to the model as instructions changes, without a person having to update it by hand.

#### Scenario: Save a run
- **WHEN** the agent is run on a candidate file with a save folder
- **THEN** a file is written in that folder that contains the candidate id, the model name, the prompt version and the result

#### Scenario: Prompt version follows the prompt
- **WHEN** the agent's instruction text is edited
- **THEN** the prompt version of the next saved run differs from the previous one

#### Scenario: No save requested
- **WHEN** the agent is run without a save folder
- **THEN** no file is written

#### Scenario: Failed run is not saved
- **WHEN** a run stops with an error
- **THEN** no saved-run file is written for it
