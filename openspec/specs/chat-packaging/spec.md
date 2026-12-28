# chat-packaging Specification

## Purpose

Defines how the chat service is packaged (a Docker image with no secret inside), what CI builds and tests, and that no credential is kept in the repository.

## Requirements

### Requirement: Container image
The repository SHALL contain a Dockerfile that builds an image running the service as a non-root user, from a locked install of the service and the agent code it imports, with the synthetic catalog inside the image. The image MUST NOT contain a `.env` file, a credential, the `learning/` folder or `docs/00-PLAN.md`; a `.dockerignore` SHALL keep them out of the build context. The model key SHALL be given when the container runs.

#### Scenario: Build
- **WHEN** the image is built from the repository root
- **THEN** it starts the service on a documented port and answers `GET /health`

#### Scenario: No secret inside
- **WHEN** the image contents are listed
- **THEN** no `.env` file and no key are present

### Requirement: CI builds and tests
CI SHALL run the service tests with no network call to a model and no key, and SHALL build the image; it SHOULD start the built container without a key and call `GET /health`.

#### Scenario: Pull request
- **WHEN** a change is pushed
- **THEN** the `chat` job runs the tests and builds the image, and the job fails if either fails

### Requirement: No secret in the repository
No file of the service, its tests, its transcripts or its image definition SHALL contain a credential, and the service MUST read the model key and any tracing key only from the environment. (Run locally, the agent's model loader also reads the git-ignored `agent/.env`; the image contains no such file.)

#### Scenario: Key from the environment only
- **WHEN** the service starts with the key set in the environment
- **THEN** it works, and the key appears in no log line, no error response and no saved transcript
