## ADDED Requirements

### Requirement: Diagrams in the image
The Docker image SHALL contain the two diagram files that `GET /img/{name}` serves, at the same relative path from the repository root as in the repository (`docs/img/`).

#### Scenario: Image serves a diagram
- **WHEN** the container is started and `GET /img/process-a-agent-run.svg` is called
- **THEN** the answer is 200
