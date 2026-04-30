"""Permission checks for action execution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class PermissionDecision:
    allowed: bool
    reason: str


def check_permission(action_type: str, action_input: dict[str, Any]) -> PermissionDecision:
    if action_type == "write" and not action_input.get("user_confirmed"):
        return PermissionDecision(
            allowed=False,
            reason="Write action blocked: explicit user_confirmed=true is required.",
        )
    return PermissionDecision(allowed=True, reason="Allowed")
