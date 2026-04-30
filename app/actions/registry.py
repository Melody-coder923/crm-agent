"""Loads the Action Registry from YAML and exposes structured access."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

REGISTRY_PATH = Path(__file__).parent / "registry.yaml"

_TYPE_TO_JSON: dict[str, str] = {
    "string": "string",
    "integer": "integer",
    "boolean": "boolean",
    "array": "array",
    "object": "object",
}


def _build_input_json_schema(input_spec: dict[str, Any]) -> dict[str, Any]:
    properties: dict[str, Any] = {}
    required: list[str] = []
    for field, spec in input_spec.items():
        if isinstance(spec, str):
            properties[field] = {"type": _TYPE_TO_JSON.get(spec, "string")}
            continue
        prop: dict[str, Any] = {"type": _TYPE_TO_JSON.get(spec.get("type", "string"), "string")}
        if "description" in spec:
            prop["description"] = spec["description"]
        if "default" in spec:
            prop["default"] = spec["default"]
        properties[field] = prop
        if spec.get("required"):
            required.append(field)
    schema: dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema


@lru_cache(maxsize=1)
def load_registry() -> dict[str, Any]:
    with REGISTRY_PATH.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    actions: dict[str, dict[str, Any]] = {}
    for name, definition in raw["actions"].items():
        input_spec = definition.get("input_schema", {})
        actions[name] = {
            "name": name,
            "description": definition["description"],
            "topic": definition["topic"],
            "type": definition.get("type", "read"),
            "input_schema_raw": input_spec,
            "input_schema": _build_input_json_schema(input_spec),
            "output_schema": definition.get("output_schema", {}),
        }

    topics = raw.get("topics", {})
    return {"actions": actions, "topics": topics}


def list_actions() -> list[dict[str, Any]]:
    return list(load_registry()["actions"].values())


def get_action(name: str) -> dict[str, Any] | None:
    return load_registry()["actions"].get(name)


def get_topic(name: str) -> dict[str, Any] | None:
    return load_registry()["topics"].get(name)


def list_topics() -> list[str]:
    return list(load_registry()["topics"].keys())


def actions_for_topic(topic: str) -> list[str]:
    t = get_topic(topic)
    return t.get("actions", []) if t else []
