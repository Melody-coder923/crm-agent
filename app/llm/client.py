"""Anthropic Claude wrapper.

Provides:
- Topic classification
- Schema-strict argument extraction via tool use
- Grounded response generation

Falls back to deterministic rules when the API key is absent so the system
remains demoable without network access.
"""
from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from typing import Any

from app.config import get_settings
from app.llm import prompts

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, api_key: str = "", model: str = "claude-haiku-4-5-20251001") -> None:
        self.api_key = api_key
        self.model = model
        self._client = None
        if api_key:
            try:
                from anthropic import Anthropic

                self._client = Anthropic(api_key=api_key)
            except ImportError:
                logger.warning("anthropic SDK not installed; LLM features disabled.")
                self._client = None
            except Exception as e:
                logger.warning("Failed to initialize Anthropic client: %s", e)
                self._client = None

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def classify_topic(self, query: str, topics: list[str]) -> str | None:
        if not self.enabled:
            return None
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=64,
                system=[
                    {
                        "type": "text",
                        "text": prompts.TOPIC_CLASSIFIER_SYSTEM,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[
                    {
                        "role": "user",
                        "content": f"Available topics: {', '.join(topics)}\n\nUser query: {query}",
                    }
                ],
            )
            text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip().lower()
            for topic in topics:
                if topic in text:
                    return topic
            return None
        except Exception as e:
            logger.warning("LLM topic classification failed: %s", e)
            return None

    def extract_arguments(
        self,
        query: str,
        action_name: str,
        input_schema: dict[str, Any],
    ) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        tool = {
            "name": f"return_{action_name}_arguments",
            "description": f"Return the arguments for the {action_name} CRM action.",
            "input_schema": input_schema,
        }
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=512,
                system=[
                    {
                        "type": "text",
                        "text": prompts.ARGUMENT_EXTRACTION_SYSTEM,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                tools=[tool],
                tool_choice={"type": "tool", "name": tool["name"]},
                messages=[{"role": "user", "content": f"User query: {query}"}],
            )
            for block in resp.content:
                if getattr(block, "type", None) == "tool_use":
                    return dict(block.input or {})
            return None
        except Exception as e:
            logger.warning("LLM argument extraction failed: %s", e)
            return None

    def generate_response(self, query: str, action_name: str, action_output: dict[str, Any]) -> str | None:
        if not self.enabled:
            return None
        payload = json.dumps({
            "user_query": query,
            "action": action_name,
            "action_output": action_output,
        }, default=str)
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=600,
                system=[
                    {
                        "type": "text",
                        "text": prompts.GENERATOR_SYSTEM,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": payload}],
            )
            text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip()
            return text or None
        except Exception as e:
            logger.warning("LLM generation failed: %s", e)
            return None


@lru_cache(maxsize=1)
def get_llm_client() -> LLMClient:
    s = get_settings()
    return LLMClient(api_key=s.anthropic_api_key, model=s.anthropic_model)


# ---------------------------------------------------------------------------
# Deterministic fallback helpers used when the LLM is unavailable.
# ---------------------------------------------------------------------------

_KNOWN_ACCOUNT_TOKENS = (
    "Acme",
    "Globex",
    "Nimbus",
    "Initech",
    "Stark",
    "Wayne",
    "Pied Piper",
    "Soylent",
)


def fallback_extract_arguments(query: str, action_name: str, input_schema: dict[str, Any]) -> dict[str, Any]:
    """A best-effort regex extractor for offline mode."""
    args: dict[str, Any] = {}
    properties: dict[str, Any] = input_schema.get("properties", {})

    for field, spec in properties.items():
        field_type = spec.get("type", "string")
        default = spec.get("default")
        if field == "limit":
            m = re.search(r"\b(\d+)\b", query)
            args[field] = int(m.group(1)) if m else (default if default is not None else 10)
        elif field in ("account_name", "opportunity_name"):
            args[field] = _extract_proper_noun(query) or ""
        elif field == "new_stage":
            args[field] = _extract_stage(query) or ""
        elif field == "tone":
            args[field] = _extract_tone(query) or (default or "professional")
        elif field == "user_confirmed":
            args[field] = _detect_confirmation(query)
        else:
            if field_type == "integer":
                args[field] = default if default is not None else 0
            elif field_type == "boolean":
                args[field] = bool(default) if default is not None else False
            elif field_type == "array":
                args[field] = []
            else:
                args[field] = default if default is not None else ""
    return args


_BOUNDARY_TOKENS = (
    " to ",
    " stage",
    " opportunity",
    " account",
    " deal",
    " is ",
    " from ",
    " into ",
    " doing",
    " right now",
    " this quarter",
    ", confirmed",
    "?",
    ".",
)


def _trim_at_boundary(text: str) -> str:
    lowered = text.lower()
    cut = len(text)
    for tok in _BOUNDARY_TOKENS:
        idx = lowered.find(tok)
        if idx != -1:
            cut = min(cut, idx)
    return text[:cut].strip()


def _extract_proper_noun(query: str) -> str | None:
    for token in _KNOWN_ACCOUNT_TOKENS:
        if token.lower() in query.lower():
            m = re.search(rf"({re.escape(token)}[\w\s&-]*)", query, flags=re.IGNORECASE)
            if m:
                candidate = m.group(1).strip()
                candidate = re.split(r"[.,;:!?]", candidate)[0].strip()
                candidate = _trim_at_boundary(candidate)
                stop_words = {
                    "to", "for", "with", "and", "the", "this", "that",
                    "is", "in", "at", "from", "into", "as", "by",
                }
                tokens = candidate.split()
                while tokens and tokens[-1].lower() in stop_words:
                    tokens.pop()
                return " ".join(tokens) if tokens else candidate
    pattern = re.compile(r"([A-Z][\w&-]+(?:\s+[A-Z][\w&-]+){0,3})")
    matches = pattern.findall(query)
    if matches:
        return _trim_at_boundary(matches[0])
    return None


def _extract_stage(query: str) -> str | None:
    stages = [
        "Closed Won",
        "Closed Lost",
        "Negotiation",
        "Proposal",
        "Discovery",
        "Qualification",
        "Prospecting",
    ]
    lowered = query.lower()
    for stage in stages:
        if stage.lower() in lowered:
            return stage
    return None


def _extract_tone(query: str) -> str | None:
    lowered = query.lower()
    for tone in ("formal", "friendly", "professional"):
        if tone in lowered:
            return tone
    return None


def _detect_confirmation(query: str) -> bool:
    lowered = query.lower()
    return any(w in lowered for w in ("confirm", "confirmed", "go ahead", "yes do", "yes, do"))
