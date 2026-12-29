## ADDED Requirements

### Requirement: Product page
`GET /` SHALL return one self-contained HTML page titled "Program Fit AI Assistant", with no framework, no build step and no external script, font, image or tracker. The page SHALL contain, in this order: a short hero that says what the assistant does and for whom, the chat panel with suggested example prompts, a "How it works" section, and a footer with links to the GitHub repository and `/docs`. The page SHALL be responsive down to a 360 px wide screen. It SHALL be sent with a Content-Security-Policy header that allows only same-origin connections and images.

#### Scenario: Page served
- **WHEN** `GET /` is called
- **THEN** the answer is 200 HTML with a Content-Security-Policy header, the hero, the chat panel, the "How it works" section and the GitHub link

#### Scenario: No external resources
- **WHEN** the page source is read
- **THEN** it has no `src` or `href` that points to another origin except the GitHub links, and no `innerHTML`

### Requirement: Visible wording
The visible text of the page MUST NOT contain the words "demo" or "synthetic". The footer SHALL contain one small line, "Example data for illustration".

#### Scenario: Words absent
- **WHEN** the visible text of the page is searched case-insensitively for "demo" and "synthetic"
- **THEN** neither is found, and the footer line is present

### Requirement: Chat panel
The chat panel SHALL create a session id in the browser, send messages to `POST /chat`, insert reply text as text and never as markup, and show the program ids and cited source ids of each recommendation. The panel SHALL offer suggested example prompts; choosing one SHALL send it as a message. It SHALL offer a way to start a new conversation, and SHALL show service errors, including the daily limit, as the message the service returned.

#### Scenario: Example prompt
- **WHEN** a visitor chooses a suggested prompt
- **THEN** it is sent to `POST /chat` as the user message

#### Scenario: Limit reached
- **WHEN** the service answers 429
- **THEN** the panel shows the service's message and no raw error

### Requirement: Waking-up state
When a reply has not arrived after a few seconds, the panel SHALL replace the plain waiting indicator with a friendly "waking up" message that explains the first reply after a pause can take up to a minute, and SHALL remove it when the reply or an error arrives.

#### Scenario: Slow first reply
- **WHEN** a reply takes longer than the threshold
- **THEN** the waking-up message is shown, and it disappears when the reply arrives

### Requirement: Diagrams
`GET /img/{name}` SHALL serve `process-a-agent-run.svg` and `process-b-mcp.svg` as `image/svg+xml` and answer 404 for any other name. The "How it works" section SHALL cover the agent and its tools, the checks that run in code, the reviewer agent and the MCP server, and SHALL show both diagrams.

#### Scenario: Diagram served
- **WHEN** `GET /img/process-b-mcp.svg` is called
- **THEN** the answer is 200 with content type `image/svg+xml`

#### Scenario: Other file
- **WHEN** `GET /img/` is called with any other name, including a path with `..`
- **THEN** the answer is 404
