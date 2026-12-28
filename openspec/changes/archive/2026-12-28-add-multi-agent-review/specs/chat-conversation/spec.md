## ADDED Requirements

### Requirement: Optional review of recommendations
When `CHAT_REVIEW=1` the service SHALL run the reviewer on each recommendation of a recommendation turn and add to the reply one line per sentence that is not `supported`, and a `review` field to the response. Without the flag the reply and the response SHALL be as before. A failed review SHALL NOT fail the turn: the recommendations are returned without a review note.

#### Scenario: Flag on, one unsupported sentence
- **WHEN** the review marks one sentence unsupported
- **THEN** the reply names that sentence as not checked against the catalog, and the recommendations are unchanged

#### Scenario: Flag on, reviewer fails
- **WHEN** the reviewer raises an error
- **THEN** the turn still returns its recommendations and the error is logged without message text
