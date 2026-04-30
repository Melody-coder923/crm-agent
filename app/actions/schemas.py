"""Pydantic models for Action input and output validation."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GetAccountHealthInput(BaseModel):
    account_name: str


class GetAccountHealthOutput(BaseModel):
    account_id: str
    account_name: str
    risk_level: Literal["low", "medium", "high"]
    reasons: list[str]
    related_records: list[str]


class GetAtRiskAccountsInput(BaseModel):
    limit: int = 10


class GetAtRiskAccountsOutput(BaseModel):
    accounts: list[GetAccountHealthOutput]


class SummarizeOpportunityInput(BaseModel):
    opportunity_name: str


class SummarizeOpportunityOutput(BaseModel):
    opportunity_id: str
    summary: str
    risk_factors: list[str]


class UpdateOpportunityStageInput(BaseModel):
    opportunity_name: str
    new_stage: str
    user_confirmed: bool = False


class UpdateOpportunityStageOutput(BaseModel):
    opportunity_id: str
    old_stage: str
    new_stage: str
    status: Literal["success", "blocked", "failed"]


class DraftFollowUpEmailInput(BaseModel):
    account_name: str
    tone: str = Field(default="professional")


class DraftFollowUpEmailOutput(BaseModel):
    subject: str
    body: str
    grounded_records: list[str]


class SummarizeOpenCasesInput(BaseModel):
    account_name: str


class SummarizeOpenCasesOutput(BaseModel):
    account_id: str
    open_case_count: int
    summary: str
    case_ids: list[str]


INPUT_MODELS: dict[str, type[BaseModel]] = {
    "get_account_health": GetAccountHealthInput,
    "get_at_risk_accounts": GetAtRiskAccountsInput,
    "summarize_opportunity": SummarizeOpportunityInput,
    "update_opportunity_stage": UpdateOpportunityStageInput,
    "draft_follow_up_email": DraftFollowUpEmailInput,
    "summarize_open_cases": SummarizeOpenCasesInput,
}

OUTPUT_MODELS: dict[str, type[BaseModel]] = {
    "get_account_health": GetAccountHealthOutput,
    "get_at_risk_accounts": GetAtRiskAccountsOutput,
    "summarize_opportunity": SummarizeOpportunityOutput,
    "update_opportunity_stage": UpdateOpportunityStageOutput,
    "draft_follow_up_email": DraftFollowUpEmailOutput,
    "summarize_open_cases": SummarizeOpenCasesOutput,
}


def get_input_model(action_name: str) -> type[BaseModel] | None:
    return INPUT_MODELS.get(action_name)


def get_output_model(action_name: str) -> type[BaseModel] | None:
    return OUTPUT_MODELS.get(action_name)
