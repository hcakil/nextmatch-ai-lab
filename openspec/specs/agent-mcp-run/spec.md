# agent-mcp-run Specification

## Purpose

Defines how the Program Fit Agent is run with its tool calls going through the MCP server: what stays identical for the model, how the effects of the server's own limits are made visible, and how such runs are saved and scored like local runs.

## Requirements

### Requirement: Same tools for the model, executed through the server
When the agent is run against the MCP server, the model SHALL see the same tool names, descriptions, argument schemas and result text as in a local run, and each tool call SHALL be executed by the server over its protocol. The agent's graph, prompt, validation and the final-answer step MUST NOT change.

#### Scenario: Same instructions
- **WHEN** a run is saved after going through the server
- **THEN** its `prompt_version` equals the `prompt_version` of a local run of the same agent code

#### Scenario: Calls go through the server
- **WHEN** the model asks for a search
- **THEN** the call is sent to the server as a tool call and the program list in the result comes from the server's structured content

#### Scenario: Same text for the model
- **WHEN** the server returns programs, publications, an empty list or an unknown-id error for a publications lookup
- **THEN** the model receives the same text it would receive from the local tool for that result

### Requirement: Server limits are visible, not hidden
A search SHALL ask the server for its largest allowed number of results. A search that the server rejects SHALL reach the model as an empty result (the same text as a search with no match, because the agent's tools turn a program list into text and have no place for an error) and SHALL still count as a tool call. The command SHALL report, for a set of runs, how many searches returned exactly the largest allowed number of programs and how many calls the server rejected.

#### Scenario: Result limit reached
- **WHEN** a search returns the largest allowed number of programs
- **THEN** the report counts it, because more programs may have matched

#### Scenario: Rejected call
- **WHEN** the server rejects a call because of its input rules
- **THEN** the model sees the empty-result text, the call is in the run's tool calls, and the report counts it as rejected

### Requirement: Runs are saved and scored like local runs
A run through the server SHALL be saved in the same file format as a local run, so the existing eval harness scores it with the same answer key without change. The command MUST create the run folder before the first model call and MUST stop with a clear message, before any model call, when the candidate, the catalog or the model credentials are invalid or when the server cannot be started.

#### Scenario: Scored by the harness
- **WHEN** a folder of saved runs through the server is passed to `python -m evals agent`
- **THEN** it is scored with the same five checks and the same exit code rules as any other run folder

#### Scenario: Server cannot start
- **WHEN** the server process fails to start or to answer the first request
- **THEN** the command exits with an error that says so and no model is called

### Requirement: Nothing secret and nothing real
The server process SHALL NOT receive the model key. The saved runs SHALL contain only synthetic data and no key, and the key MUST NOT be printed.

#### Scenario: Server environment
- **WHEN** the command starts the server
- **THEN** the server process is started without the model credentials in its environment

### Requirement: Results are stated with their limits
The recorded results SHALL be written in the READMEs next to the earlier runs, with the number of runs and candidates, the counts of limit effects, and a statement of what the comparison cannot show.

#### Scenario: Reading the table
- **WHEN** the results table is read
- **THEN** it shows the three runs through the server next to the three runs after the search limit, and the text says that the sample is small and synthetic
