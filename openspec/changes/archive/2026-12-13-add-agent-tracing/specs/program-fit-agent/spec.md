## ADDED Requirements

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
