## ADDED Requirements

### Requirement: Daily demo limits
When started with limits, the service SHALL count each `POST /chat` that passed input validation, before any model call, against a per-client-IP daily limit and a global daily limit, where a day is a UTC calendar day. When a limit is reached the service SHALL answer `429` with code `demo_limit_reached` in the single error format, with a message that says which limit was reached and when it resets, and a `Retry-After` header. A request that is rejected for a limit MUST NOT be counted and MUST NOT call a model or create a session. `python -m chat` SHALL read the limits from `CHAT_LIMIT_PER_IP_DAY` (default 20) and `CHAT_LIMIT_PER_DAY` (default 300), where `0` turns a limit off. A service created without limits SHALL apply none.

#### Scenario: Per-IP limit
- **WHEN** one client IP has sent as many turns as the per-IP limit in one UTC day and sends another
- **THEN** the answer is 429 with code `demo_limit_reached`, and a different IP can still chat

#### Scenario: Global limit
- **WHEN** the turns of all clients in one UTC day have reached the global limit
- **THEN** every further `POST /chat` is answered 429 with code `demo_limit_reached`

#### Scenario: New day
- **WHEN** the UTC date changes
- **THEN** all counters start again from zero

#### Scenario: Invalid request
- **WHEN** a request fails input validation
- **THEN** it is answered 422 and no limit counter changes

### Requirement: Client IP behind a proxy
The client IP SHALL be the entry of `X-Forwarded-For` that is `CHAT_TRUSTED_PROXY_HOPS` entries from the right (default 1), so that only entries added by trusted proxies are read; with `0`, or when the header has fewer entries, the socket address SHALL be used. IP addresses MUST NOT be written to logs.

#### Scenario: Forged header
- **WHEN** a caller sends its own `X-Forwarded-For` and one trusted proxy appends the real address
- **THEN** the counted address is the one the proxy appended

### Requirement: Restricted CORS
Cross-origin browser calls SHALL be allowed only from the origins listed in `CHAT_CORS_ORIGINS`. When the variable is unset, the service SHALL send no CORS headers.

#### Scenario: Listed origin
- **WHEN** a request carries an `Origin` that is in the list
- **THEN** the response allows that origin

#### Scenario: Other origin
- **WHEN** a request carries an `Origin` that is not in the list
- **THEN** the response carries no allow-origin header

### Requirement: Chat web page
`GET /` SHALL return one self-contained HTML page (no framework, no build step, no external script) that creates a session id in the browser, sends messages to `POST /chat`, and shows each reply with the program ids and cited source ids of its recommendations. The page SHALL say that all data is synthetic and that the service sleeps when idle, so the first reply can take about a minute. Reply text MUST be inserted as text, not as markup. The page SHALL be sent with a Content-Security-Policy header. `GET /docs` SHALL serve the API documentation.

#### Scenario: Page served
- **WHEN** `GET /` is called
- **THEN** the answer is 200 HTML that mentions synthetic data and the idle sleep, and carries a Content-Security-Policy header

#### Scenario: Docs served
- **WHEN** `GET /docs` is called
- **THEN** the API documentation page is returned
