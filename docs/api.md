# API Reference

## Base URL

`http://localhost:8000`

## Endpoints

### `GET /health`

Returns service status, the active data source, and whether the LLM is enabled.

```json
{
  "status": "ok",
  "data_source": "mock",
  "llm_enabled": true
}
```

### `POST /agent/query`

Run the full agent loop against a natural-language query.

**Request**
```json
{ "query": "Show me at-risk accounts this quarter" }
```

**Response**
```json
{
  "topic": "account_health",
  "action": "get_at_risk_accounts",
  "action_input": {"limit": 10},
  "action_output": { "accounts": [...] },
  "verified": true,
  "verification_reasons": ["All checks passed."],
  "response": "Found 2 at-risk accounts: ...",
  "data_source": "mock",
  "extraction_mode": "llm",
  "generation_mode": "llm",
  "audit_id": 17,
  "latency_ms": 421
}
```

### `GET /actions`

List every registered action with its description, topic, type, input schema, and output schema.

### `GET /actions/{action_name}`

Fetch a single action definition.

### `POST /actions/execute`

Bypass the planner and run an action directly with explicit input. Useful for tooling and integration tests.

```json
{
  "action_name": "get_account_health",
  "input": {"account_name": "Acme Corp"}
}
```

### `GET /accounts`

List all CRM accounts.

### `GET /accounts/{account_id}`

Fetch a single account by id.

### `GET /audit-logs?limit=50&offset=0`

Paginated list of agent invocations.

### `GET /audit-logs/{audit_id}`

A single audit entry with full input, output, verification, and timing data.
