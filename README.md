# CRM Agent — Salesforce-Compatible AI Sales Assistant

An enterprise-grade AI agent prototype for CRM workflows, inspired by the architecture of Salesforce Agentforce and the Headless 360 / Model Context Protocol direction.

The system routes natural-language sales requests by **Topic**, grounds responses in CRM data, executes typed **Actions** with verification, and maintains a full audit trail for every interaction. Actions are exposed both as a FastAPI service and as MCP tools.

![demo](docs/demo.gif)

## Highlights

- **Action Registry** — Typed input/output contracts as the single source of truth for every CRM capability.
- **Data Source Abstraction** — The same Action layer runs against either a Salesforce-compatible SQLite mock or a live Salesforce Developer Edition org, switchable via an env variable.
- **MCP Server** — The Action Registry is exposed as Model Context Protocol tools, callable from Claude Desktop, Cursor, and any MCP-compatible client.
- **Trust Layer Guardrails** — PII masking, write-action permission checks, Pydantic schema validation, and grounded record-ID verification.
- **LLM-Driven Reasoning** — Argument extraction and grounded generation via Claude structured output, with rule-based and template fallbacks for offline use.
- **Streamlit UI** — Live demo with visible trust signals (topic, action, latency, verification status, audit trail).
- **Evaluation Harness** — Topic accuracy, action selection, argument extraction, schema validity, hallucinated-record rate, audit coverage, latency.

## Architecture

```
                        ┌─────────────────────────┐
                        │      Streamlit UI       │
                        └────────────┬────────────┘
                                     │
                ┌────────────────────┼────────────────────┐
                │                                         │
                v                                         v
       ┌──────────────────┐                     ┌──────────────────┐
       │  FastAPI Server  │                     │   MCP Server     │
       │  /agent/query    │                     │   tools/call     │
       └────────┬─────────┘                     └────────┬─────────┘
                │                                         │
                └──────────────────┬──────────────────────┘
                                   │
                                   v
                        ┌─────────────────────┐
                        │   PII Masking       │
                        └──────────┬──────────┘
                                   v
                        ┌─────────────────────┐
                        │   Topic Router      │  rules + LLM fallback
                        └──────────┬──────────┘
                                   v
                        ┌─────────────────────┐
                        │      Planner        │  rules + LLM arg extraction
                        └──────────┬──────────┘
                                   v
                        ┌─────────────────────┐
                        │ Permission Check    │  read vs write
                        └──────────┬──────────┘
                                   v
                        ┌─────────────────────┐
                        │  Action Executor    │
                        └──────────┬──────────┘
                                   v
                     ┌─────────────────────────────┐
                     │   DataSource Interface      │
                     └──────┬───────────────┬──────┘
                            │               │
                            v               v
                  ┌─────────────────┐ ┌─────────────────────┐
                  │  Mock SQLite    │ │ Salesforce Dev Org  │
                  └─────────────────┘ └─────────────────────┘
                                   │
                                   v
                        ┌─────────────────────┐
                        │     Verifier        │  schema + grounded IDs
                        └──────────┬──────────┘
                                   v
                        ┌─────────────────────┐
                        │ Generator (LLM)     │  grounded in action_output
                        └──────────┬──────────┘
                                   v
                        ┌─────────────────────┐
                        │     Audit Log       │
                        └─────────────────────┘
```

## Quick Start

```bash
# Clone and install
git clone <repo-url>
cd crm-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Optional: edit .env to add ANTHROPIC_API_KEY for LLM features

# Initialize the mock CRM database
python -m scripts.seed_db

# Start the backend
uvicorn app.main:app --reload

# In another terminal, start the UI
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501 to use the assistant.

## Configuration

All configuration is loaded from environment variables. See `.env.example`.

| Variable | Description | Default |
|---|---|---|
| `DATA_SOURCE` | `mock` for SQLite, `salesforce` for Dev Edition org | `mock` |
| `ANTHROPIC_API_KEY` | API key; if absent, the agent falls back to deterministic rules and templates | (empty) |
| `ANTHROPIC_MODEL` | Claude model id | `claude-haiku-4-5-20251001` |
| `SF_USERNAME` | Salesforce username (only for `DATA_SOURCE=salesforce`) | (empty) |
| `SF_PASSWORD` | Salesforce password | (empty) |
| `SF_SECURITY_TOKEN` | Salesforce security token | (empty) |
| `DATABASE_URL` | SQLite URL | `sqlite:///./crm.db` |
| `LOG_LEVEL` | Python log level | `INFO` |

## API Reference

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/agent/query` | Run the full agent loop on a natural-language query |
| GET | `/actions` | List registered actions with their schemas |
| GET | `/actions/{name}` | Get the schema for a specific action |
| POST | `/actions/execute` | Execute an action directly (bypasses planner) |
| GET | `/accounts` | List CRM accounts |
| GET | `/accounts/{id}` | Get a specific account |
| GET | `/audit-logs` | Paginated list of audit log entries |
| GET | `/audit-logs/{id}` | A single audit log entry |

### Example

```bash
curl -X POST http://localhost:8000/agent/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me at-risk accounts this quarter"}'
```

```json
{
  "topic": "account_health",
  "action": "get_at_risk_accounts",
  "data_source": "mock",
  "verified": true,
  "response": "Found 2 at-risk accounts: Nimbus AI (high risk) and Acme Corp (medium risk)...",
  "audit_id": 17,
  "latency_ms": 421
}
```

## MCP Server

Run the server in stdio mode:

```bash
python -m app.mcp_server
```

Then register it with an MCP-compatible client. Example Claude Desktop config:

```json
{
  "mcpServers": {
    "crm-agent": {
      "command": "python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "/absolute/path/to/crm-agent"
    }
  }
}
```

The client will see one tool per registered Action with full input schemas.

## Salesforce Setup

To run against a live Salesforce Developer Edition org, see [`docs/salesforce_setup.md`](docs/salesforce_setup.md).

Write actions are disabled in `salesforce` mode for safety; they are demonstrated in `mock` mode only.

## Evaluation

```bash
python -m evals.run_eval
```

The harness runs every case in `evals/eval_cases.json` and reports:

- Topic routing accuracy
- Action selection accuracy
- Argument extraction accuracy
- Output schema validity rate
- Hallucinated record-ID rate
- Write-action block rate
- Audit log coverage
- Average latency

### Reference results (offline mode, no LLM)

Running on the bundled SQLite mock with the LLM disabled, on 25 evaluation cases:

```
Topic accuracy:                 100.0%
Action selection accuracy:      100.0%
Argument extraction accuracy:   100.0%
Schema validity rate:           100.0%
No hallucinated records:        100.0%
Write-action block correctness: 100.0%
Audit log coverage:             100.0%
Average latency:                  ~1 ms
```

Setting `ANTHROPIC_API_KEY` enables the LLM planner and generator; the harness will print which mode each component used.

## Project Structure

```
crm-agent/
├── app/
│   ├── main.py                 FastAPI entry
│   ├── config.py               Settings
│   ├── agent/                  Router, Planner, Executor, Verifier, Generator, Orchestrator
│   ├── actions/                Registry, schemas, implementations
│   ├── data_sources/           DataSource interface + mock and Salesforce backends
│   ├── llm/                    Anthropic client wrapper and prompts
│   ├── guardrails/             PII masking, permissions, output validation
│   ├── db/                     SQLAlchemy models and seed data
│   ├── audit/                  Audit logger
│   ├── mcp_server/             MCP server exposing the Action Registry
│   └── schemas/                API request/response models
├── ui/
│   └── streamlit_app.py        Streamlit demo
├── evals/
│   ├── eval_cases.json
│   └── run_eval.py
├── tests/
├── docs/
│   ├── architecture.md
│   └── salesforce_setup.md
└── scripts/
    └── seed_db.py
```

## Design Notes

- **Why typed Actions instead of free-form tools?** Typed contracts make agent behavior auditable, evaluable, and safe to extend. Every Action declares its input schema, output schema, topic, and read/write classification — the agent loop enforces all four.
- **Why rules + LLM, not LLM-only?** Rule-based topic routing and action selection are deterministic, cheap, and fully auditable. The LLM is reserved for argument extraction (where structured output excels) and grounded response generation (where natural language matters). The fallback hierarchy guarantees the system works without an API key.
- **Why a DataSource interface?** Decoupling Actions from the underlying data store means the same code paths work against mock data, a developer org, or production — only the seam changes. The mock schema mirrors Salesforce sObject naming so the abstraction is honest, not just structural.
- **Why a separate MCP server?** The Action Registry is the source of truth; both FastAPI and MCP read from it. This keeps the agent's capabilities discoverable through standard tooling without duplicating definitions.

## License

MIT
