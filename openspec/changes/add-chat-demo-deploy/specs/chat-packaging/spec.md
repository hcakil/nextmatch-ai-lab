## ADDED Requirements

### Requirement: Render blueprint
The repository SHALL contain a `render.yaml` that deploys the service from `chat/Dockerfile` on a free web service with `GET /health` as its health check. The file MUST NOT contain a credential: the model key SHALL be declared so that it is entered in the Render dashboard.

#### Scenario: Blueprint read
- **WHEN** `render.yaml` is read
- **THEN** the key variable is declared without a value and every other variable has a non-secret default
