# Architecture

## Overview

The CRM Agent processes a natural-language user query through a deterministic, layered pipeline:

```
query
  → mask_pii
  → classify_topic              (rules + LLM fallback)
  → plan                        (rule-based action selection + LLM argument extraction)
  → check_permission            (read vs write)
  → execute_action              (DataSource: mock or Salesforce)
  → verify                      (Pydantic schema + record-id grounding)
  → generate                    (LLM-grounded or template fallback)
  → write_audit_log
  → return AgentResult
```

Each stage has a single responsibility and produces a value that the next stage consumes. The shape of the response (`AgentResult`) carries every signal needed to reconstruct what happened: topic, action, action input, action output, verification status and reasons, generation mode, latency, and the audit log id.

## The Action Registry

`app/actions/registry.yaml` is the single source of truth for the agent's capabilities. Every action declares:

- A short description used by both the planner and the MCP tool listing.
- A topic (used by the router to constrain action selection).
- A type — `read` or `write`. Write actions require explicit `user_confirmed=true` to execute.
- A typed input schema (used to drive LLM tool-use, the FastAPI endpoint, the MCP server, and tests).
- A typed output schema (used by the verifier).

Adding a new capability is a four-step process:
1. Add an entry to `registry.yaml`.
2. Add Pydantic input/output models to `app/actions/schemas.py`.
3. Implement a handler in `app/actions/crm_actions.py` and register it in `ACTION_HANDLERS`.
4. Optionally extend the planner's rule-based selection if the action has a distinct trigger.

Both the FastAPI service and the MCP server read from this registry, so the action becomes reachable from every interface at once.

## Data Source Abstraction

`app/data_sources/base.py` defines the `DataSource` protocol used by every action handler. Two implementations exist:

- `MockSQLiteSource` — a SQLite database seeded with realistic CRM data using Salesforce-compatible field names (`Id`, `Name`, `AnnualRevenue`, `StageName`, `Health_Score__c`, etc.). Supports writes.
- `SalesforceSource` — a `simple-salesforce` wrapper that issues SOQL against a Salesforce Developer Edition org. Read-only.

The factory selects an implementation based on `DATA_SOURCE`. Action code never imports either implementation directly. Switching backends is a one-line environment change.

## LLM Integration

The LLM client (`app/llm/client.py`) is invoked at three points:

1. **Topic classification fallback** — if no rule matches, the LLM is asked to choose from the canonical topic list.
2. **Argument extraction** — every action's input schema is forwarded as an Anthropic tool-use schema, and the LLM is forced (`tool_choice`) to return arguments that conform to it. This eliminates the need for free-form parsing.
3. **Response generation** — the action output JSON is sent to the LLM with a system prompt that forbids inventing facts. Output is constrained to information present in the action output.

Each of these steps has a deterministic fallback: rule-based topic classification, regex-based argument extraction, and template-based response generation. The system never blocks on LLM availability.

## Guardrails

The agent enforces the following invariants:

- **PII masking** — emails, phone numbers, and SSNs are masked before any text leaves the process for the LLM.
- **Write authorization** — actions of type `write` require `user_confirmed=true` in the input. Without it, the executor short-circuits and returns `status=blocked`.
- **Schema validation** — both inputs and outputs are validated against Pydantic models. Invalid output triggers a verifier failure.
- **Record grounding** — the verifier scans the action output for any string matching a Salesforce-style record id and confirms with the data source that the record exists. Hallucinated ids fail verification.

## Audit Trail

Every agent invocation writes a row to `audit_logs` with: timestamp, original query, masked query, topic, action name, action input JSON, action output JSON, verification status, verification reasons, generated response, data source, LLM provider, and latency in milliseconds. The audit log is served verbatim from `/audit-logs` so that every trust signal in the UI is independently inspectable.

## MCP Server

`app/mcp_server/server.py` mounts the same Action Registry as MCP tools using the official `mcp` Python SDK. Running `python -m app.mcp_server` exposes the actions over stdio, callable from any MCP-compatible client (Claude Desktop, Cursor, etc.). Permission and verification logic are applied identically to the FastAPI path.
