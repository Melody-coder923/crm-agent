"""Action executor: validate input, dispatch to the handler, validate output."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.actions import schemas
from app.actions.crm_actions import get_handler
from app.data_sources.base import DataSource


@dataclass
class ExecutionResult:
    output: dict[str, Any]
    error: str | None = None


def execute_action(action_name: str, action_input: dict[str, Any], ds: DataSource) -> ExecutionResult:
    handler = get_handler(action_name)
    if handler is None:
        return ExecutionResult(output={}, error=f"Unknown action '{action_name}'")

    input_model = schemas.get_input_model(action_name)
    if input_model is not None:
        try:
            validated = input_model.model_validate(action_input).model_dump()
        except ValidationError as e:
            return ExecutionResult(output={}, error=f"Input validation failed: {e}")
    else:
        validated = action_input

    try:
        output = handler(validated, ds)
    except Exception as e:
        return ExecutionResult(output={}, error=f"Action raised: {e!r}")

    return ExecutionResult(output=output)
