"""Audit log writer and reader."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import desc, select

from app.db.database import SessionLocal
from app.db.models import AuditLog


def write_audit_log(
    user_query: str,
    masked_query: str,
    topic: str | None,
    action_name: str | None,
    action_input: dict[str, Any] | None,
    action_output: dict[str, Any] | None,
    verification_status: str,
    verification_reasons: list[str] | None,
    final_response: str | None,
    data_source: str,
    llm_used: str,
    latency_ms: int,
) -> int:
    with SessionLocal() as s:
        log = AuditLog(
            timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            user_query=user_query,
            masked_query=masked_query,
            topic=topic,
            action_name=action_name,
            action_input=json.dumps(action_input or {}, default=str),
            action_output=json.dumps(action_output or {}, default=str),
            verification_status=verification_status,
            verification_reasons=json.dumps(verification_reasons or []),
            final_response=final_response,
            data_source=data_source,
            llm_used=llm_used,
            latency_ms=latency_ms,
        )
        s.add(log)
        s.commit()
        s.refresh(log)
        return log.id


def _row_to_dict(row: AuditLog) -> dict[str, Any]:
    return {
        "id": row.id,
        "timestamp": row.timestamp,
        "user_query": row.user_query,
        "masked_query": row.masked_query,
        "topic": row.topic,
        "action_name": row.action_name,
        "action_input": json.loads(row.action_input) if row.action_input else {},
        "action_output": json.loads(row.action_output) if row.action_output else {},
        "verification_status": row.verification_status,
        "verification_reasons": json.loads(row.verification_reasons) if row.verification_reasons else [],
        "final_response": row.final_response,
        "data_source": row.data_source,
        "llm_used": row.llm_used,
        "latency_ms": row.latency_ms,
    }


def list_audit_logs(limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    with SessionLocal() as s:
        rows = (
            s.execute(select(AuditLog).order_by(desc(AuditLog.id)).limit(limit).offset(offset))
            .scalars()
            .all()
        )
        return [_row_to_dict(r) for r in rows]


def get_audit_log(audit_id: int) -> dict[str, Any] | None:
    with SessionLocal() as s:
        row = s.execute(select(AuditLog).where(AuditLog.id == audit_id)).scalar_one_or_none()
        return _row_to_dict(row) if row else None
