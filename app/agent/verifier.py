"""Verifier: confirm that an action's output is well-typed and grounded in real records."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from app.actions import schemas
from app.data_sources.base import DataSource

_SF_ID_RE = re.compile(r"^(?:001|003|006|500)\w{12,15}$")


@dataclass
class VerificationResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)


def _collect_record_ids(value: Any, out: list[str]) -> None:
    if isinstance(value, str):
        if _SF_ID_RE.match(value):
            out.append(value)
    elif isinstance(value, dict):
        for v in value.values():
            _collect_record_ids(v, out)
    elif isinstance(value, list):
        for v in value:
            _collect_record_ids(v, out)


def verify(action_name: str, action_output: dict[str, Any], ds: DataSource) -> VerificationResult:
    reasons: list[str] = []

    output_model = schemas.get_output_model(action_name)
    if output_model is not None:
        try:
            output_model.model_validate(action_output)
        except ValidationError as e:
            reasons.append(f"Output schema invalid: {e.errors()[0].get('msg', 'invalid')}")

    record_ids: list[str] = []
    _collect_record_ids(action_output, record_ids)

    for record_id in record_ids:
        if record_id == "unknown":
            continue
        try:
            if not ds.record_exists(record_id):
                reasons.append(f"Hallucinated record id: {record_id}")
        except Exception as e:
            reasons.append(f"Record existence check failed for {record_id}: {e}")

    return VerificationResult(passed=not reasons, reasons=reasons or ["All checks passed."])
