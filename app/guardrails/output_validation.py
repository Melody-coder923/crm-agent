"""Helper for ad-hoc Pydantic-based output validation."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ValidationError


def validate_output(model: type[BaseModel] | None, output: dict[str, Any]) -> tuple[bool, str | None]:
    if model is None:
        return True, None
    try:
        model.model_validate(output)
    except ValidationError as e:
        return False, str(e)
    return True, None
