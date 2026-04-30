"""Common SQL queries used by the mock data source."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Account, Case, Contact, Opportunity


def _account_to_dict(a: Account) -> dict[str, Any]:
    return {
        "Id": a.Id,
        "Name": a.Name,
        "Industry": a.Industry,
        "AnnualRevenue": a.AnnualRevenue,
        "Health_Score__c": a.Health_Score__c,
        "OwnerId": a.OwnerId,
        "CreatedDate": a.CreatedDate,
    }


def _contact_to_dict(c: Contact) -> dict[str, Any]:
    return {
        "Id": c.Id,
        "AccountId": c.AccountId,
        "Name": c.Name,
        "Email": c.Email,
        "Phone": c.Phone,
        "Title": c.Title,
    }


def _opportunity_to_dict(o: Opportunity) -> dict[str, Any]:
    return {
        "Id": o.Id,
        "AccountId": o.AccountId,
        "Name": o.Name,
        "StageName": o.StageName,
        "Amount": o.Amount,
        "CloseDate": o.CloseDate,
        "Probability": o.Probability,
        "Last_Activity_Days__c": o.Last_Activity_Days__c,
    }


def _case_to_dict(c: Case) -> dict[str, Any]:
    return {
        "Id": c.Id,
        "AccountId": c.AccountId,
        "Subject": c.Subject,
        "Priority": c.Priority,
        "Status": c.Status,
        "Days_Open__c": c.Days_Open__c,
    }


def find_account_by_name(session: Session, name: str) -> dict[str, Any] | None:
    stmt = select(Account).where(Account.Name == name)
    row = session.execute(stmt).scalar_one_or_none()
    if row is None:
        like_stmt = select(Account).where(Account.Name.ilike(f"%{name}%"))
        row = session.execute(like_stmt).scalars().first()
    return _account_to_dict(row) if row else None


def get_all_accounts(session: Session) -> list[dict[str, Any]]:
    rows = session.execute(select(Account)).scalars().all()
    return [_account_to_dict(r) for r in rows]


def get_account_by_id(session: Session, account_id: str) -> dict[str, Any] | None:
    row = session.execute(select(Account).where(Account.Id == account_id)).scalar_one_or_none()
    return _account_to_dict(row) if row else None


def get_open_cases(session: Session, account_id: str) -> list[dict[str, Any]]:
    stmt = select(Case).where(Case.AccountId == account_id, Case.Status != "Closed")
    rows = session.execute(stmt).scalars().all()
    return [_case_to_dict(r) for r in rows]


def get_open_opportunities(session: Session, account_id: str) -> list[dict[str, Any]]:
    stmt = select(Opportunity).where(
        Opportunity.AccountId == account_id,
        Opportunity.StageName.notin_(["Closed Won", "Closed Lost"]),
    )
    rows = session.execute(stmt).scalars().all()
    return [_opportunity_to_dict(r) for r in rows]


def find_opportunity_by_name(session: Session, name: str) -> dict[str, Any] | None:
    stmt = select(Opportunity).where(Opportunity.Name == name)
    row = session.execute(stmt).scalar_one_or_none()
    if row is None:
        like_stmt = select(Opportunity).where(Opportunity.Name.ilike(f"%{name}%"))
        row = session.execute(like_stmt).scalars().first()
    return _opportunity_to_dict(row) if row else None


def update_opportunity_stage(session: Session, opportunity_id: str, new_stage: str) -> dict[str, Any] | None:
    row = session.execute(
        select(Opportunity).where(Opportunity.Id == opportunity_id)
    ).scalar_one_or_none()
    if row is None:
        return None
    old_stage = row.StageName
    row.StageName = new_stage
    session.commit()
    return {"Id": row.Id, "old_stage": old_stage, "new_stage": new_stage}


def record_exists(session: Session, record_id: str) -> bool:
    if not record_id:
        return False
    prefix = record_id[:3]
    if prefix == "001":
        return session.execute(select(Account).where(Account.Id == record_id)).scalar_one_or_none() is not None
    if prefix == "003":
        return session.execute(select(Contact).where(Contact.Id == record_id)).scalar_one_or_none() is not None
    if prefix == "006":
        return session.execute(select(Opportunity).where(Opportunity.Id == record_id)).scalar_one_or_none() is not None
    if prefix == "500":
        return session.execute(select(Case).where(Case.Id == record_id)).scalar_one_or_none() is not None
    return False
