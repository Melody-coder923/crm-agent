"""FastAPI entry point exposing the agent loop and Action Registry over HTTP."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.actions import registry
from app.agent.executor import execute_action
from app.agent.orchestrator import run_agent
from app.agent.verifier import verify
from app.audit.logger import get_audit_log, list_audit_logs
from app.config import get_settings
from app.data_sources import get_data_source
from app.db.database import engine
from app.db.models import Base
from app.schemas.api import (
    AgentQueryRequest,
    AgentQueryResponse,
    ExecuteActionRequest,
    ExecuteActionResponse,
    HealthResponse,
)

settings = get_settings()
logging.basicConfig(level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="CRM Agent",
    description="Salesforce-compatible AI sales assistant.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    ds = get_data_source()
    return HealthResponse(
        status="ok",
        data_source=ds.name,
        llm_enabled=settings.llm_enabled,
    )


@app.post("/agent/query", response_model=AgentQueryResponse)
def agent_query(req: AgentQueryRequest) -> AgentQueryResponse:
    result = run_agent(req.query)
    return AgentQueryResponse(**result.to_dict())


@app.get("/actions")
def list_action_definitions() -> dict[str, list[dict]]:
    return {"actions": registry.list_actions()}


@app.get("/actions/{action_name}")
def get_action_definition(action_name: str) -> dict:
    action = registry.get_action(action_name)
    if action is None:
        raise HTTPException(status_code=404, detail=f"Unknown action '{action_name}'")
    return action


@app.post("/actions/execute", response_model=ExecuteActionResponse)
def execute_action_endpoint(req: ExecuteActionRequest) -> ExecuteActionResponse:
    if registry.get_action(req.action_name) is None:
        raise HTTPException(status_code=404, detail=f"Unknown action '{req.action_name}'")
    ds = get_data_source()
    execution = execute_action(req.action_name, req.input, ds)
    if execution.error:
        raise HTTPException(status_code=400, detail=execution.error)
    verification = verify(req.action_name, execution.output, ds)
    return ExecuteActionResponse(
        action=req.action_name,
        output=execution.output,
        verified=verification.passed,
        verification_reasons=verification.reasons,
    )


@app.get("/accounts")
def list_accounts() -> dict[str, list[dict]]:
    ds = get_data_source()
    return {"accounts": ds.get_all_accounts()}


@app.get("/accounts/{account_id}")
def get_account(account_id: str) -> dict:
    ds = get_data_source()
    account = ds.get_account_by_id(account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@app.get("/audit-logs")
def audit_logs(limit: int = 50, offset: int = 0) -> dict[str, list[dict]]:
    return {"items": list_audit_logs(limit=limit, offset=offset)}


@app.get("/audit-logs/{audit_id}")
def audit_log(audit_id: int) -> dict:
    log = get_audit_log(audit_id)
    if log is None:
        raise HTTPException(status_code=404, detail="Audit log not found")
    return log
