"""Action implementations. Every action receives a DataSource and a typed input dict."""
from __future__ import annotations

from typing import Any, Callable

from app.data_sources.base import DataSource, WriteNotSupportedError


def _classify_risk(account: dict[str, Any], cases: list[dict[str, Any]], opps: list[dict[str, Any]]) -> tuple[str, list[str]]:
    reasons: list[str] = []
    risk = "low"
    health = account.get("Health_Score__c") or 0

    if health and health < 50:
        risk = "high"
        reasons.append(f"Health score is {health} (below 50).")

    high_priority_open = [c for c in cases if c.get("Priority") == "High" and c.get("Status") != "Closed"]
    if len(high_priority_open) >= 2:
        risk = "high"
        reasons.append(f"{len(high_priority_open)} open high-priority support cases.")
    elif len(high_priority_open) == 1 and risk != "high":
        risk = "medium"
        reasons.append("One open high-priority support case.")

    stale_opps = [o for o in opps if (o.get("Last_Activity_Days__c") or 0) > 30]
    if stale_opps:
        if risk != "high":
            risk = "medium" if risk == "low" else risk
        reasons.append(f"{len(stale_opps)} opportunity/opportunities with no recent activity.")

    low_prob_opps = [o for o in opps if (o.get("Probability") or 100) < 40]
    if low_prob_opps and risk == "low":
        risk = "medium"
        reasons.append(f"{len(low_prob_opps)} opportunity/opportunities with low win probability.")

    if 50 <= health <= 70 and risk == "low":
        risk = "medium"
        reasons.append(f"Health score is {health} (in caution zone).")

    if not reasons:
        reasons.append("No major risk signals detected.")

    return risk, reasons


def get_account_health(input_data: dict[str, Any], ds: DataSource) -> dict[str, Any]:
    account_name = input_data["account_name"]
    account = ds.find_account_by_name(account_name)
    if account is None:
        return {
            "account_id": "unknown",
            "account_name": account_name,
            "risk_level": "high",
            "reasons": [f"Account '{account_name}' was not found in CRM records."],
            "related_records": [],
        }
    cases = ds.get_open_cases(account["Id"])
    opps = ds.get_open_opportunities(account["Id"])
    risk, reasons = _classify_risk(account, cases, opps)
    related = [c["Id"] for c in cases] + [o["Id"] for o in opps]
    return {
        "account_id": account["Id"],
        "account_name": account["Name"],
        "risk_level": risk,
        "reasons": reasons,
        "related_records": related,
    }


def get_at_risk_accounts(input_data: dict[str, Any], ds: DataSource) -> dict[str, Any]:
    limit = int(input_data.get("limit") or 10)
    results: list[dict[str, Any]] = []
    for account in ds.get_all_accounts():
        cases = ds.get_open_cases(account["Id"])
        opps = ds.get_open_opportunities(account["Id"])
        risk, reasons = _classify_risk(account, cases, opps)
        if risk in ("medium", "high"):
            related = [c["Id"] for c in cases] + [o["Id"] for o in opps]
            results.append({
                "account_id": account["Id"],
                "account_name": account["Name"],
                "risk_level": risk,
                "reasons": reasons,
                "related_records": related,
            })
    risk_order = {"high": 0, "medium": 1, "low": 2}
    results.sort(key=lambda r: risk_order.get(r["risk_level"], 99))
    return {"accounts": results[:limit]}


def summarize_opportunity(input_data: dict[str, Any], ds: DataSource) -> dict[str, Any]:
    name = input_data["opportunity_name"]
    opp = ds.find_opportunity_by_name(name)
    if opp is None:
        return {
            "opportunity_id": "unknown",
            "summary": f"Opportunity '{name}' was not found.",
            "risk_factors": ["No matching CRM record."],
        }
    risk_factors: list[str] = []
    if (opp.get("Probability") or 100) < 40:
        risk_factors.append(f"Low win probability ({opp.get('Probability')}%).")
    if (opp.get("Last_Activity_Days__c") or 0) > 30:
        risk_factors.append(f"No activity in {opp.get('Last_Activity_Days__c')} days.")
    if (opp.get("Amount") or 0) >= 500_000:
        risk_factors.append("High-value deal: requires close monitoring.")
    if not risk_factors:
        risk_factors.append("No major risk factors detected.")
    summary = (
        f"{opp['Name']} is in stage {opp.get('StageName')} with expected value "
        f"${(opp.get('Amount') or 0):,} and probability {opp.get('Probability')}%. "
        f"Close date: {opp.get('CloseDate')}."
    )
    return {
        "opportunity_id": opp["Id"],
        "summary": summary,
        "risk_factors": risk_factors,
    }


def update_opportunity_stage(input_data: dict[str, Any], ds: DataSource) -> dict[str, Any]:
    name = input_data["opportunity_name"]
    new_stage = input_data["new_stage"]
    confirmed = bool(input_data.get("user_confirmed"))

    opp = ds.find_opportunity_by_name(name)
    if opp is None:
        return {
            "opportunity_id": "unknown",
            "old_stage": "",
            "new_stage": new_stage,
            "status": "failed",
        }

    if not confirmed:
        return {
            "opportunity_id": opp["Id"],
            "old_stage": opp.get("StageName") or "",
            "new_stage": new_stage,
            "status": "blocked",
        }

    try:
        result = ds.update_opportunity_stage(opp["Id"], new_stage)
    except WriteNotSupportedError:
        return {
            "opportunity_id": opp["Id"],
            "old_stage": opp.get("StageName") or "",
            "new_stage": new_stage,
            "status": "blocked",
        }
    if result is None:
        return {
            "opportunity_id": opp["Id"],
            "old_stage": opp.get("StageName") or "",
            "new_stage": new_stage,
            "status": "failed",
        }
    return {
        "opportunity_id": result["Id"],
        "old_stage": result["old_stage"] or "",
        "new_stage": result["new_stage"],
        "status": "success",
    }


def draft_follow_up_email(input_data: dict[str, Any], ds: DataSource) -> dict[str, Any]:
    account_name = input_data["account_name"]
    tone = input_data.get("tone") or "professional"
    account = ds.find_account_by_name(account_name)
    if account is None:
        return {
            "subject": f"Follow-up regarding {account_name}",
            "body": f"Account '{account_name}' was not found; no grounded context is available.",
            "grounded_records": [],
        }
    opps = ds.get_open_opportunities(account["Id"])
    cases = ds.get_open_cases(account["Id"])

    salutation = "Hello" if tone in ("professional", "formal") else "Hi"
    closing = "Best regards" if tone == "formal" else "Best"

    deal_line = ""
    if opps:
        names = ", ".join(o["Name"] for o in opps[:2])
        deal_line = f" I wanted to share a quick update on {names} and align on next steps."

    case_line = ""
    if cases:
        case_line = (
            f" We are also actively tracking {len(cases)} open support item(s) on your account "
            "and want to make sure we close them out promptly."
        )

    body = (
        f"{salutation} team at {account['Name']},\n\n"
        f"Thank you for the continued partnership.{deal_line}{case_line}\n\n"
        "Please let me know a convenient time this week to connect and review the latest plan.\n\n"
        f"{closing},\nAccount Team"
    )

    return {
        "subject": f"Follow-up on next steps with {account['Name']}",
        "body": body,
        "grounded_records": [o["Id"] for o in opps] + [c["Id"] for c in cases],
    }


def summarize_open_cases(input_data: dict[str, Any], ds: DataSource) -> dict[str, Any]:
    name = input_data["account_name"]
    account = ds.find_account_by_name(name)
    if account is None:
        return {
            "account_id": "unknown",
            "open_case_count": 0,
            "summary": f"Account '{name}' was not found.",
            "case_ids": [],
        }
    cases = ds.get_open_cases(account["Id"])
    if not cases:
        return {
            "account_id": account["Id"],
            "open_case_count": 0,
            "summary": f"No open cases for {account['Name']}.",
            "case_ids": [],
        }
    high = [c for c in cases if c.get("Priority") == "High"]
    summary = (
        f"{account['Name']} has {len(cases)} open case(s); "
        f"{len(high)} marked High priority. "
        + "; ".join(f"{c['Subject']} ({c.get('Priority')})" for c in cases[:3])
    )
    return {
        "account_id": account["Id"],
        "open_case_count": len(cases),
        "summary": summary,
        "case_ids": [c["Id"] for c in cases],
    }


ACTION_HANDLERS: dict[str, Callable[[dict[str, Any], DataSource], dict[str, Any]]] = {
    "get_account_health": get_account_health,
    "get_at_risk_accounts": get_at_risk_accounts,
    "summarize_opportunity": summarize_opportunity,
    "update_opportunity_stage": update_opportunity_stage,
    "draft_follow_up_email": draft_follow_up_email,
    "summarize_open_cases": summarize_open_cases,
}


def get_handler(action_name: str) -> Callable[[dict[str, Any], DataSource], dict[str, Any]] | None:
    return ACTION_HANDLERS.get(action_name)
