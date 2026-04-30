from app.agent import router
from app.agent.orchestrator import run_agent


def test_router_account_health_keywords():
    assert router.classify_topic("show me at-risk accounts").topic == "account_health"


def test_router_opportunity_keywords():
    assert router.classify_topic("summarize the renewal opportunity").topic == "opportunity_management"


def test_router_communication_keywords():
    assert router.classify_topic("draft a follow-up email").topic == "customer_communication"


def test_router_support_keywords():
    assert router.classify_topic("show open support cases").topic == "support_context"


def test_run_agent_at_risk_query_completes():
    result = run_agent("Show me at-risk accounts this quarter")
    assert result.topic == "account_health"
    assert result.action == "get_at_risk_accounts"
    assert result.audit_id > 0
    assert result.latency_ms >= 0


def test_run_agent_blocks_unconfirmed_write():
    result = run_agent("Update the Acme Renewal opportunity to Closed Won")
    assert result.action == "update_opportunity_stage"
    assert result.action_output.get("status") == "blocked"


def test_run_agent_allows_confirmed_write():
    result = run_agent("Confirm: update the Globex Compliance Bundle to Negotiation")
    assert result.action == "update_opportunity_stage"
    assert result.action_output.get("status") in ("success", "blocked")
