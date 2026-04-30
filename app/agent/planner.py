"""Planner: pick an action within a topic and extract its arguments.

Action selection is rule-based for determinism and auditability.
Argument extraction prefers the LLM (structured output via tool use)
and falls back to deterministic regex parsing when no LLM is available.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.actions import registry
from app.llm.client import LLMClient, fallback_extract_arguments


@dataclass
class PlanResult:
    action: str
    arguments: dict[str, Any]
    extraction_mode: str  # "llm" | "fallback"


def _select_action(topic: str, query: str) -> str:
    q = query.lower()

    if topic == "account_health":
        at_risk_signals = [
            "at-risk",
            "at risk",
            "risky accounts",
            "accounts are risky",
            "all risk",
            "list risk",
            "show me risk",
            "show me at",
            "top ",
        ]
        if any(k in q for k in at_risk_signals):
            return "get_at_risk_accounts"
        return "get_account_health"

    if topic == "opportunity_management":
        write_signals = [
            "update ",
            "change stage",
            "move to",
            "move ",
            "set stage",
            "set ",
            "mark as",
            "promote ",
        ]
        if any(k in q for k in write_signals):
            return "update_opportunity_stage"
        return "summarize_opportunity"

    if topic == "customer_communication":
        return "draft_follow_up_email"

    if topic == "support_context":
        return "summarize_open_cases"

    return "get_account_health"


def plan(topic: str, query: str, llm: LLMClient | None = None) -> PlanResult:
    action_name = _select_action(topic, query)
    action_def = registry.get_action(action_name)
    input_schema = action_def["input_schema"] if action_def else {"type": "object", "properties": {}}

    arguments: dict[str, Any] | None = None
    mode = "fallback"

    if llm is not None and llm.enabled:
        arguments = llm.extract_arguments(query, action_name, input_schema)
        if arguments is not None:
            mode = "llm"

    if arguments is None:
        arguments = fallback_extract_arguments(query, action_name, input_schema)
        mode = "fallback"

    return PlanResult(action=action_name, arguments=arguments, extraction_mode=mode)
