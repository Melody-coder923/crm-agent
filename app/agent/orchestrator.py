"""End-to-end agent loop wired together."""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Any

from app.actions import registry
from app.agent import generator, planner, router, verifier
from app.agent.executor import execute_action
from app.audit.logger import write_audit_log
from app.data_sources import get_data_source
from app.guardrails.permissions import check_permission
from app.guardrails.pii_masking import mask_pii
from app.llm.client import get_llm_client


@dataclass
class AgentResult:
    topic: str
    action: str
    action_input: dict[str, Any]
    action_output: dict[str, Any]
    verified: bool
    verification_reasons: list[str]
    response: str
    data_source: str
    extraction_mode: str
    generation_mode: str
    audit_id: int
    latency_ms: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_agent(query: str) -> AgentResult:
    start = time.perf_counter()

    masked_query = mask_pii(query)
    llm = get_llm_client()
    ds = get_data_source()

    topic_result = router.classify_topic(masked_query, llm=llm)
    plan_result = planner.plan(topic_result.topic, masked_query, llm=llm)

    action_def = registry.get_action(plan_result.action)
    action_type = action_def.get("type", "read") if action_def else "read"

    permission = check_permission(action_type, plan_result.arguments)
    if not permission.allowed:
        action_output = {
            "opportunity_id": "unknown",
            "old_stage": "",
            "new_stage": plan_result.arguments.get("new_stage", ""),
            "status": "blocked",
            "_blocked_reason": permission.reason,
        }
        verification = verifier.VerificationResult(
            passed=True, reasons=[f"Write blocked by guardrail: {permission.reason}"]
        )
    else:
        execution = execute_action(plan_result.action, plan_result.arguments, ds)
        if execution.error:
            action_output = {"_error": execution.error}
            verification = verifier.VerificationResult(passed=False, reasons=[execution.error])
        else:
            action_output = execution.output
            verification = verifier.verify(plan_result.action, action_output, ds)

    generation = generator.generate(
        query=masked_query,
        action_name=plan_result.action,
        action_output=action_output,
        llm=llm,
    )

    latency_ms = int((time.perf_counter() - start) * 1000)

    audit_id = write_audit_log(
        user_query=query,
        masked_query=masked_query,
        topic=topic_result.topic,
        action_name=plan_result.action,
        action_input=plan_result.arguments,
        action_output=action_output,
        verification_status="passed" if verification.passed else "failed",
        verification_reasons=verification.reasons,
        final_response=generation.text,
        data_source=ds.name,
        llm_used=("anthropic" if llm.enabled else "none"),
        latency_ms=latency_ms,
    )

    return AgentResult(
        topic=topic_result.topic,
        action=plan_result.action,
        action_input=plan_result.arguments,
        action_output=action_output,
        verified=verification.passed,
        verification_reasons=verification.reasons,
        response=generation.text,
        data_source=ds.name,
        extraction_mode=plan_result.extraction_mode,
        generation_mode=generation.mode,
        audit_id=audit_id,
        latency_ms=latency_ms,
    )
