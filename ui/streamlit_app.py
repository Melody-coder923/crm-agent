"""Streamlit UI for the CRM Agent.

Provides a single-page interface that calls the FastAPI backend and surfaces
trust signals — topic, action, latency, verification status, and audit trail.
"""
from __future__ import annotations

import os

import requests
import streamlit as st

API_BASE = os.environ.get("API_BASE", "http://localhost:8000")

PRESETS = [
    "Show me at-risk accounts this quarter",
    "What is the health of Acme Corp?",
    "Summarize the Acme Renewal opportunity",
    "Draft a follow-up email for Acme Corp",
    "Update the Acme Renewal opportunity to Closed Won",
    "Confirm: update the Acme Renewal opportunity to Closed Won",
    "Summarize open cases for Wayne Enterprises",
]

st.set_page_config(page_title="CRM Agent", layout="wide")
st.title("CRM Agent")
st.caption("Salesforce-compatible AI sales assistant")


def _api_get(path: str):
    try:
        r = requests.get(f"{API_BASE}{path}", timeout=15)
        r.raise_for_status()
        return r.json(), None
    except Exception as e:
        return None, str(e)


def _api_post(path: str, payload: dict):
    try:
        r = requests.post(f"{API_BASE}{path}", json=payload, timeout=60)
        r.raise_for_status()
        return r.json(), None
    except Exception as e:
        return None, str(e)


with st.sidebar:
    st.header("Backend")
    health, err = _api_get("/health")
    if err:
        st.error(f"Backend unreachable at {API_BASE}\n\n{err}")
    else:
        st.success(f"Connected to {API_BASE}")
        st.write(f"**Data source:** `{health['data_source']}`")
        st.write(f"**LLM enabled:** {'yes' if health['llm_enabled'] else 'no (rule fallback)'}")

    st.divider()
    st.header("Sample queries")
    for preset in PRESETS:
        if st.button(preset, use_container_width=True):
            st.session_state["query_text"] = preset

    st.divider()
    st.header("Audit trail")
    logs, _ = _api_get("/audit-logs?limit=10")
    if logs:
        for item in logs.get("items", []):
            st.write(f"`#{item['id']}` {item['action_name']} — {item['verification_status']}")

query = st.text_input(
    "Ask the CRM agent",
    key="query_text",
    placeholder="e.g. Show me at-risk accounts this quarter",
)
run = st.button("Run", type="primary")

if run and query.strip():
    with st.spinner("Running agent..."):
        result, err = _api_post("/agent/query", {"query": query})

    if err:
        st.error(err)
    else:
        col_main, col_signals = st.columns([2, 1])

        with col_main:
            st.subheader("Response")
            st.write(result["response"])

            with st.expander("Action input"):
                st.json(result["action_input"])

            with st.expander("Action output"):
                st.json(result["action_output"])

        with col_signals:
            st.subheader("Trust signals")
            st.metric("Topic", result["topic"])
            st.metric("Action", result["action"])
            verified_label = "verified" if result["verified"] else "failed"
            st.metric("Verification", verified_label)
            st.metric("Latency", f"{result['latency_ms']} ms")
            st.caption(f"Data source: {result['data_source']}")
            st.caption(f"Argument extraction: {result['extraction_mode']}")
            st.caption(f"Generation: {result['generation_mode']}")

            with st.expander("Verification reasons"):
                for r in result["verification_reasons"]:
                    st.write(f"- {r}")

            st.divider()
            audit_id = result["audit_id"]
            st.caption(f"Audit log id: {audit_id}")
            audit, _ = _api_get(f"/audit-logs/{audit_id}")
            if audit:
                with st.expander("Full audit log entry"):
                    st.json(audit)
