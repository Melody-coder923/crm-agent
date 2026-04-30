"""Topic router: rule-based first, LLM fallback for ambiguous queries."""
from __future__ import annotations

from dataclasses import dataclass

from app.actions import registry
from app.llm.client import LLMClient


@dataclass
class TopicResult:
    topic: str
    mode: str  # "rules" | "llm" | "default"


_RULES: list[tuple[str, list[str]]] = [
    (
        "customer_communication",
        ["email", "follow up", "follow-up", "draft", "outreach", "compose"],
    ),
    (
        "support_context",
        ["case", "support", "ticket", "issue", "incident", "complaint"],
    ),
    (
        "opportunity_management",
        [
            "opportunity",
            "deal",
            "pipeline",
            "stage",
            "renewal",
            "upsell",
            "expansion",
            "rollout",
            "bundle",
            "negotiation",
            "closed won",
            "closed lost",
            "discovery",
            "qualification",
            "proposal",
            "prospecting",
            " update ",
            "move to",
            "set stage",
            "mark as",
        ],
    ),
    (
        "account_health",
        [
            "risk",
            "risky",
            "at-risk",
            "at risk",
            "account health",
            "health score",
            "churn",
            "health of",
            "doing",
        ],
    ),
]


def classify_topic(query: str, llm: LLMClient | None = None) -> TopicResult:
    q = query.lower()
    for topic, keywords in _RULES:
        if any(k in q for k in keywords):
            return TopicResult(topic=topic, mode="rules")

    if llm is not None and llm.enabled:
        topic = llm.classify_topic(query, registry.list_topics())
        if topic and topic in registry.list_topics():
            return TopicResult(topic=topic, mode="llm")

    return TopicResult(topic="account_health", mode="default")
