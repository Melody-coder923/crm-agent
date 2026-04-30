from app.actions import schemas
from app.actions.crm_actions import (
    draft_follow_up_email,
    get_account_health,
    get_at_risk_accounts,
    summarize_open_cases,
    summarize_opportunity,
    update_opportunity_stage,
)
from app.data_sources.mock_sqlite import MockSQLiteSource


def test_get_account_health_returns_valid_schema():
    ds = MockSQLiteSource()
    out = get_account_health({"account_name": "Acme Corp"}, ds)
    schemas.GetAccountHealthOutput.model_validate(out)
    assert out["account_name"] == "Acme Corp"
    assert out["risk_level"] in ("low", "medium", "high")


def test_get_account_health_unknown_account():
    ds = MockSQLiteSource()
    out = get_account_health({"account_name": "Nonexistent Co"}, ds)
    assert out["account_id"] == "unknown"
    assert out["risk_level"] == "high"


def test_get_at_risk_accounts_only_returns_medium_or_high():
    ds = MockSQLiteSource()
    out = get_at_risk_accounts({"limit": 20}, ds)
    schemas.GetAtRiskAccountsOutput.model_validate(out)
    assert all(a["risk_level"] in ("medium", "high") for a in out["accounts"])


def test_summarize_opportunity_known():
    ds = MockSQLiteSource()
    out = summarize_opportunity({"opportunity_name": "Acme Renewal 2026"}, ds)
    schemas.SummarizeOpportunityOutput.model_validate(out)
    assert out["opportunity_id"].startswith("006")


def test_update_opportunity_stage_blocked_without_confirmation():
    ds = MockSQLiteSource()
    out = update_opportunity_stage(
        {
            "opportunity_name": "Acme Renewal 2026",
            "new_stage": "Closed Won",
            "user_confirmed": False,
        },
        ds,
    )
    assert out["status"] == "blocked"


def test_update_opportunity_stage_succeeds_when_confirmed():
    ds = MockSQLiteSource()
    out = update_opportunity_stage(
        {
            "opportunity_name": "Globex Compliance Bundle",
            "new_stage": "Negotiation",
            "user_confirmed": True,
        },
        ds,
    )
    assert out["status"] == "success"
    assert out["new_stage"] == "Negotiation"


def test_draft_follow_up_email_grounded():
    ds = MockSQLiteSource()
    out = draft_follow_up_email({"account_name": "Acme Corp", "tone": "professional"}, ds)
    schemas.DraftFollowUpEmailOutput.model_validate(out)
    assert "Acme Corp" in out["body"]


def test_summarize_open_cases_known_account():
    ds = MockSQLiteSource()
    out = summarize_open_cases({"account_name": "Wayne Enterprises"}, ds)
    schemas.SummarizeOpenCasesOutput.model_validate(out)
    assert out["open_case_count"] >= 1
