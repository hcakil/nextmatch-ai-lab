# mcp-server Specification

## Purpose

Defines what the local MCP server over the synthetic program catalog offers (two read-only tools and one resource over stdio), how it validates and bounds input and output, how it reports errors, and what it never does.

## Requirements

### Requirement: Local read-only tool server
The server SHALL run over stdio, offer exactly two tools named `search_programs` and `get_program_publications`, and offer no prompts and no tool that writes. Each tool SHALL be marked as read-only. The server MUST NOT make network calls, MUST NOT read credentials, and MUST NOT write to stdout anything that is not a protocol message; logs go to stderr.

#### Scenario: Tools are listed
- **WHEN** a client asks the server for its tools
- **THEN** it receives `search_programs` and `get_program_publications`, each with an input schema, an output schema and a read-only marker, and no other tool

#### Scenario: Nothing but protocol on stdout
- **WHEN** the server handles a call that fails
- **THEN** the failure is reported in the protocol and any log text goes to stderr

### Requirement: Program search
The `search_programs` tool SHALL take a query, an optional specialty, an optional visa type and an optional maximum number of results, and SHALL return the matching programs best match first, with the same matching rules as the agent's search: a program is returned only if it shares a word with the query. Each program SHALL carry its id, institution, specialty, tier, accepted visa types, city, state and research areas. The result SHALL be limited to the requested maximum, which defaults to 5 and MUST NOT exceed 10.

#### Scenario: A match
- **WHEN** the tool is called with a query that matches two programs
- **THEN** it returns those two programs, the best match first, with all their fields

#### Scenario: Filters
- **WHEN** the tool is called with a specialty and a visa type
- **THEN** only programs of that specialty that accept that visa type are returned

#### Scenario: No match
- **WHEN** the query matches no program
- **THEN** the tool returns an empty list and a short message that says no program matched and that the search matches words, not meaning; the message describes the result and does not tell the client what to do next

#### Scenario: Result limit
- **WHEN** more programs match than the requested maximum
- **THEN** only the maximum number is returned

### Requirement: Program publications
The `get_program_publications` tool SHALL take a program id and SHALL return the publications linked to that program, each with its id, title, authors, year and abstract. A program that exists but has no linked publication SHALL give an empty list.

#### Scenario: A program with publications
- **WHEN** the tool is called with the id of a program that has two publications
- **THEN** it returns both with all their fields

#### Scenario: Unknown program id
- **WHEN** the tool is called with an id that is not in the catalog
- **THEN** the call fails as a tool error (a result marked as an error, not a protocol error) whose message names the id

### Requirement: Validated inputs
Every tool input SHALL be validated before the catalog is touched. A query SHALL be 1 to 200 characters; a specialty, a visa type and a program id SHALL be 1 to 50 characters; the maximum number of results SHALL be an integer from 1 to 10. Text inputs SHALL contain only letters, digits, spaces and the characters `,` `.` `'` `-` `/` `(` `)`. An input that breaks a rule SHALL be rejected as a tool error and MUST NOT reach the catalog.

#### Scenario: Empty query
- **WHEN** the query is empty or only spaces
- **THEN** the call is rejected as a tool error

#### Scenario: Too long
- **WHEN** the query has more than 200 characters
- **THEN** the call is rejected as a tool error

#### Scenario: Disallowed characters
- **WHEN** a text input contains a character outside the allowed set
- **THEN** the call is rejected as a tool error

#### Scenario: Limit out of range
- **WHEN** the maximum number of results is 0 or 11
- **THEN** the call is rejected as a tool error

### Requirement: Structured results
Each tool SHALL declare an output schema and SHALL return its result as structured content that conforms to it. For clients that read only text, the same data SHALL also be returned as serialized JSON in a text content block.

#### Scenario: Both forms agree
- **WHEN** a tool call succeeds
- **THEN** the structured content validates against the declared output schema and the text content holds the same data as JSON

### Requirement: Catalog resource
The server SHALL offer the program catalog as one read-only resource that lists every program with the same fields as a search result, and MUST NOT offer a way to change it.

#### Scenario: Read the catalog
- **WHEN** a client reads the catalog resource
- **THEN** it receives every program of the loaded catalog

### Requirement: Catalog text is data
Descriptions of the tools and the text of the catalog are data for the client. The server MUST NOT put instructions for the client or the model into a tool result, and the tool descriptions SHALL say that returned text is catalog data.

#### Scenario: Result text in the catalog
- **WHEN** a catalog entry contains text that reads like an instruction
- **THEN** the server returns it unchanged as a field value and adds no instruction of its own

### Requirement: Synthetic data and a secret-free repository
The server SHALL load only the synthetic catalog from a data folder given at start, with the repository's synthetic data as the default. A missing or invalid catalog MUST stop the server at start with a clear error that names the file, and MUST NOT print any secret.

#### Scenario: Invalid catalog
- **WHEN** the server is started on a data folder whose programs file is missing
- **THEN** it exits with an error that names the file before it accepts any call
