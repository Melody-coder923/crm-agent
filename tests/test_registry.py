from app.actions import registry


def test_registry_loads_actions():
    actions = registry.list_actions()
    names = {a["name"] for a in actions}
    assert {
        "get_account_health",
        "get_at_risk_accounts",
        "summarize_opportunity",
        "update_opportunity_stage",
        "draft_follow_up_email",
        "summarize_open_cases",
    }.issubset(names)


def test_registry_action_has_input_schema():
    a = registry.get_action("get_account_health")
    assert a is not None
    assert a["input_schema"]["type"] == "object"
    assert "account_name" in a["input_schema"]["properties"]
    assert "account_name" in a["input_schema"].get("required", [])


def test_topic_to_actions_mapping():
    assert "get_account_health" in registry.actions_for_topic("account_health")
    assert "draft_follow_up_email" in registry.actions_for_topic("customer_communication")
