# chat-api Specification

## Purpose

Defines the HTTP interface of the chat service (POST /chat and GET /health), its input rules, its single error format, its bounded in-memory sessions, its request logs and its optional tracing.

## Requirements

### Requirement: Chat endpoint
The service SHALL offer `POST /chat` taking a session id and a message and returning a JSON body with the session id, the reply text, a status (`needs_info`, `recommendations` or `answer`), the names of missing fields (empty unless the status is `needs_info`), the validated recommendations of this turn (empty unless the status is `recommendations`), the names of the tools called in the turn, and the turn number. A session id not seen before SHALL create a session.

#### Scenario: New session
- **WHEN** a message arrives with a session id the service has not seen
- **THEN** a session is created and the turn number of the reply is 1

#### Scenario: Same session again
- **WHEN** a second message arrives with the same session id
- **THEN** it is handled with the history of the first and the turn number is 2

### Requirement: Health endpoint
The service SHALL offer `GET /health`, which MUST NOT call a model, and returns a status of `ok` and whether the model credentials are configured, never the credentials themselves.

#### Scenario: No key configured
- **WHEN** the service is started without a model key and `GET /health` is called
- **THEN** the answer is `ok` with the credentials reported as not configured

### Requirement: Validated input
A session id SHALL be 8 to 64 characters of letters, digits, `-` and `_`. A message SHALL be 1 to 2000 characters and not only spaces. A request that breaks a rule SHALL be rejected with an error response before any model call.

#### Scenario: Bad session id
- **WHEN** the session id is 3 characters long or contains a space
- **THEN** the request is rejected with a validation error that names the field

#### Scenario: Empty or long message
- **WHEN** the message is empty, only spaces, or longer than 2000 characters
- **THEN** the request is rejected with a validation error and the session is unchanged

### Requirement: One error format
Every error response SHALL be JSON with an `error` object holding a stable `code` and a `message`, and MUST NOT contain a stack trace, a credential or the text of another session. Validation errors SHALL use status 422; a missing or unusable model credential or a model that cannot be reached SHALL use 503 with code `model_unavailable`; a model answer that does not fit the expected structure SHALL use 502 with code `invalid_model_output`; a session that has reached its turn cap SHALL use 429 with code `session_full`.

#### Scenario: No key at chat time
- **WHEN** `POST /chat` is called and the model key is not set
- **THEN** the answer is 503 with code `model_unavailable` and no key or path in the message

#### Scenario: Unexpected failure
- **WHEN** a part of the service raises an error it does not handle
- **THEN** the answer is 500 with code `internal_error` and a generic message, and the details go to the log only

### Requirement: Bounded in-memory sessions
Sessions SHALL be kept in memory. A session SHALL accept at most 30 turns. The store SHALL hold at most 1000 sessions and, when full, SHALL drop the session that was used longest ago. A session unused for 60 minutes SHALL be dropped. Two requests for the same session SHALL be handled one after the other, not at the same time.

#### Scenario: Turn cap
- **WHEN** a session has had 30 turns and a 31st message arrives
- **THEN** the answer is 429 with code `session_full` and the session is unchanged

#### Scenario: Store full
- **WHEN** a new session arrives while 1000 sessions exist
- **THEN** the least recently used session is dropped and the new one is created

### Requirement: Structured request logs
For every request the service SHALL write one structured (JSON) log line to stderr with the session id, the turn number, the outcome (status or error code), the latency in milliseconds and the names of the tools called. The log MUST NOT contain the text of the user's message, the reply, or any credential.

#### Scenario: A chat turn
- **WHEN** a turn is handled
- **THEN** one log line holds those fields and none of the message text

### Requirement: Optional tracing
When tracing is switched on and the tracing credentials are set, each turn SHALL be sent to Langfuse as in the agent, tagged with the session id; with tracing off, the service MUST NOT load the tracing library or need its credentials.

#### Scenario: Tracing off
- **WHEN** the service runs without the tracing switch
- **THEN** no tracing credential is needed and none is read
