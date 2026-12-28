# chat-conversation Specification

## Purpose

Defines how the chat service builds a candidate profile over a conversation, asks for what is missing, recommends through the existing agent, answers follow-up questions with a checked reply, and keeps sessions apart.

## Requirements

### Requirement: A profile built from the conversation
The service SHALL keep, per session, a profile of the candidate with four parts: target specialty, research summary, visa need and preferred state. Each user message SHALL be read by the model into updates to that profile, and the updates SHALL be merged into the profile in code. The visa need SHALL have three states: not yet stated, stated as none, and stated as a visa type; "not yet stated" MUST NOT be treated as "none".

#### Scenario: Details given over two messages
- **WHEN** the user gives a specialty in the first message and a visa need in the second
- **THEN** the profile holds both after the second message

#### Scenario: No visa mentioned
- **WHEN** the user has not said anything about a visa
- **THEN** the visa need stays "not yet stated"

#### Scenario: A stated change
- **WHEN** the user later says they need a different visa type
- **THEN** the profile holds the new visa type

### Requirement: Ask for what is missing
When the specialty or the visa need is not yet stated, the service SHALL ask for it instead of recommending, and the decision that something is missing SHALL be made in code from the profile, not by the model. The question SHALL name the missing field and SHALL be a fixed text per field. A missing research summary or preferred state MUST NOT block a recommendation.

#### Scenario: Visa need missing
- **WHEN** the user gives a specialty and research but no visa information
- **THEN** the reply asks whether a visa is needed, the reply status says information is needed, the missing field is named, and no recommendation is given

#### Scenario: Both missing
- **WHEN** the first message states neither
- **THEN** the reply asks for both fields in one message

#### Scenario: Answered later
- **WHEN** the user answers the question in the next message
- **THEN** that message is read into the profile and the service goes on to recommend

### Requirement: Recommend through the existing agent
When the specialty and the visa need are stated, and no recommendation has been given or a stated part of the profile has changed since the last one, the service SHALL run the existing agent graph with the profile as the candidate and SHALL build the reply from the agent's validated result. Every recommended program MUST come from that validated result, with its rank, rationale and source ids. The service MUST NOT show a recommendation that the agent's validation rejected. A research summary the user never gave SHALL be passed to the agent as a fixed text that says it was not stated.

#### Scenario: First recommendation
- **WHEN** the profile becomes complete
- **THEN** the reply lists the validated recommendations, each with its program id, rationale and source ids, and the reply status says that recommendations were given

#### Scenario: Nothing fits
- **WHEN** the agent's validated result has no recommendation
- **THEN** the reply says no program fits and gives the agent's reason

#### Scenario: No repeat without a change
- **WHEN** the profile is unchanged since the last recommendation
- **THEN** the agent is not run again

#### Scenario: Profile changed after a recommendation
- **WHEN** the user states a different specialty or visa need after a recommendation
- **THEN** the agent is run again with the new profile and the reply holds the new validated result

### Requirement: Answer follow-up questions from the history
When the profile is complete and unchanged, the service SHALL answer the user's message with the model, given the conversation history, the last validated result and the agent's two tools. A follow-up about a program in a given state SHALL be answerable from the catalog through a read-only tool that lists programs by two-letter state code. The number of tool calls in one follow-up SHALL be limited to the agent's limit. Every program id and publication id in a follow-up reply MUST exist in the catalog and MUST have appeared in a tool result or in a recommendation of this session; a reply that breaks this SHALL be replaced by a fixed reply that says the answer could not be checked, and the failure SHALL be logged.

#### Scenario: Why this program
- **WHEN** the user asks why the first program was recommended
- **THEN** the reply is built from the conversation and cites only ids from this session

#### Scenario: A program in a state
- **WHEN** the user asks whether there is a program in Ohio
- **THEN** the reply is based on the catalog programs whose state code is OH, and names none that are not in the catalog

#### Scenario: An id the session never saw
- **WHEN** the model's follow-up reply names a program id that is not in the catalog or never appeared in a tool result or recommendation
- **THEN** the user receives the fixed "could not be checked" reply instead

### Requirement: Memory limited to the session
The history of one session SHALL NOT be visible to another session, and the service MUST NOT use any data outside the synthetic catalog and the session's own messages.

#### Scenario: Two sessions
- **WHEN** two sessions are active and one states a visa need
- **THEN** the other session's profile does not hold it

### Requirement: Optional review of recommendations
When `CHAT_REVIEW=1` the service SHALL run the reviewer on each recommendation of a recommendation turn and add to the reply one line per sentence that is not `supported`, and a `review` field to the response. Without the flag the reply and the response SHALL be as before. A failed review SHALL NOT fail the turn: the recommendations are returned without a review note.

#### Scenario: Flag on, one unsupported sentence
- **WHEN** the review marks one sentence unsupported
- **THEN** the reply names that sentence as not checked against the catalog, and the recommendations are unchanged

#### Scenario: Flag on, reviewer fails
- **WHEN** the reviewer raises an error
- **THEN** the turn still returns its recommendations and the error is logged without message text
