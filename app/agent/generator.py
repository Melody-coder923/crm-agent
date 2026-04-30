"""Generator: turn an action_output dict into a natural-language reply.

Prefers the LLM with strict grounding rules in the system prompt. Falls back
to a deterministic template renderer when no LLM is available so the system
remains demoable offline.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.llm.client import LLMClient


@dataclass
class GenerationResult:
    text: str
    mode: str  # "llm" | "template"


def _template_render(action_name: str, output: dict[str, Any]) -> str:
    if action_name == "get_account_health":
        risk = output.get("risk_level", "unknown")
        name = output.get("account_name", "")
        reasons = output.get("reasons", [])
        bullet = "\n".join(f"- {r}" for r in reasons)
        return f"Account {name} is {risk} risk.\n{bullet}"

    if action_name == "get_at_risk_accounts":
        accounts = output.get("accounts", [])
        if not accounts:
            return "No at-risk accounts were found in current CRM data."
        lines = [f"Found {len(accounts)} at-risk account(s):"]
        for a in accounts:
            lines.append(f"- {a.get('account_name')} ({a.get('risk_level')} risk)")
        return "\n".join(lines)

    if action_name == "summarize_opportunity":
        summary = output.get("summary", "")
        risks = output.get("risk_factors", [])
        bullets = "\n".join(f"- {r}" for r in risks)
        return f"{summary}\n\nRisk factors:\n{bullets}"

    if action_name == "update_opportunity_stage":
        status = output.get("status")
        old = output.get("old_stage")
        new = output.get("new_stage")
        opp = output.get("opportunity_id")
        if status == "blocked":
            return (
                f"Update to stage '{new}' for opportunity {opp} was blocked. "
                "Confirmation is required to perform write actions."
            )
        if status == "success":
            return f"Updated opportunity {opp} stage from '{old}' to '{new}'."
        return f"Update for opportunity {opp} failed."

    if action_name == "draft_follow_up_email":
        return f"Subject: {output.get('subject')}\n\n{output.get('body')}"

    if action_name == "summarize_open_cases":
        return output.get("summary", "")

    return "Action completed."


def generate(query: str, action_name: str, action_output: dict[str, Any], llm: LLMClient | None = None) -> GenerationResult:
    if llm is not None and llm.enabled:
        text = llm.generate_response(query=query, action_name=action_name, action_output=action_output)
        if text:
            return GenerationResult(text=text, mode="llm")
    return GenerationResult(text=_template_render(action_name, action_output), mode="template")
