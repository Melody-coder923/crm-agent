"""Seed the SQLite database with realistic CRM sample data."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.db.database import SessionLocal, engine
from app.db.models import Account, Base, Case, Contact, Opportunity


def _today() -> datetime:
    return datetime.now(timezone.utc)


ACCOUNTS = [
    {
        "Id": "001000000000001",
        "Name": "Acme Corp",
        "Industry": "Manufacturing",
        "AnnualRevenue": 12_000_000,
        "Health_Score__c": 62,
        "OwnerId": "005000000000001",
    },
    {
        "Id": "001000000000002",
        "Name": "Globex Health",
        "Industry": "Healthcare",
        "AnnualRevenue": 25_000_000,
        "Health_Score__c": 84,
        "OwnerId": "005000000000001",
    },
    {
        "Id": "001000000000003",
        "Name": "Nimbus AI",
        "Industry": "Technology",
        "AnnualRevenue": 8_000_000,
        "Health_Score__c": 45,
        "OwnerId": "005000000000002",
    },
    {
        "Id": "001000000000004",
        "Name": "Initech Systems",
        "Industry": "Technology",
        "AnnualRevenue": 5_500_000,
        "Health_Score__c": 71,
        "OwnerId": "005000000000002",
    },
    {
        "Id": "001000000000005",
        "Name": "Stark Industries",
        "Industry": "Manufacturing",
        "AnnualRevenue": 90_000_000,
        "Health_Score__c": 92,
        "OwnerId": "005000000000001",
    },
    {
        "Id": "001000000000006",
        "Name": "Wayne Enterprises",
        "Industry": "Conglomerate",
        "AnnualRevenue": 150_000_000,
        "Health_Score__c": 38,
        "OwnerId": "005000000000003",
    },
    {
        "Id": "001000000000007",
        "Name": "Pied Piper",
        "Industry": "Technology",
        "AnnualRevenue": 2_000_000,
        "Health_Score__c": 55,
        "OwnerId": "005000000000002",
    },
    {
        "Id": "001000000000008",
        "Name": "Soylent Foods",
        "Industry": "Food & Beverage",
        "AnnualRevenue": 18_000_000,
        "Health_Score__c": 67,
        "OwnerId": "005000000000003",
    },
]


CONTACTS = [
    {
        "Id": "003000000000001",
        "AccountId": "001000000000001",
        "Name": "John Carter",
        "Email": "john.carter@acmecorp.com",
        "Phone": "415-555-0101",
        "Title": "VP Operations",
    },
    {
        "Id": "003000000000002",
        "AccountId": "001000000000002",
        "Name": "Sarah Lin",
        "Email": "sarah.lin@globexhealth.com",
        "Phone": "415-555-0102",
        "Title": "Director of IT",
    },
    {
        "Id": "003000000000003",
        "AccountId": "001000000000003",
        "Name": "Marcus Chen",
        "Email": "marcus@nimbus.ai",
        "Phone": "415-555-0103",
        "Title": "CTO",
    },
    {
        "Id": "003000000000004",
        "AccountId": "001000000000006",
        "Name": "Diana Prince",
        "Email": "d.prince@wayne.com",
        "Phone": "415-555-0104",
        "Title": "Procurement Lead",
    },
]


OPPORTUNITIES = [
    {
        "Id": "006000000000001",
        "AccountId": "001000000000001",
        "Name": "Acme Renewal 2026",
        "StageName": "Negotiation",
        "Amount": 240_000,
        "CloseDate": (_today() + timedelta(days=20)).date().isoformat(),
        "Probability": 60,
        "Last_Activity_Days__c": 12,
    },
    {
        "Id": "006000000000002",
        "AccountId": "001000000000003",
        "Name": "Nimbus Platform Expansion",
        "StageName": "Proposal",
        "Amount": 480_000,
        "CloseDate": (_today() + timedelta(days=45)).date().isoformat(),
        "Probability": 35,
        "Last_Activity_Days__c": 41,
    },
    {
        "Id": "006000000000003",
        "AccountId": "001000000000006",
        "Name": "Wayne Global Rollout",
        "StageName": "Discovery",
        "Amount": 1_200_000,
        "CloseDate": (_today() + timedelta(days=120)).date().isoformat(),
        "Probability": 25,
        "Last_Activity_Days__c": 38,
    },
    {
        "Id": "006000000000004",
        "AccountId": "001000000000005",
        "Name": "Stark Q3 Upsell",
        "StageName": "Closed Won",
        "Amount": 320_000,
        "CloseDate": (_today() - timedelta(days=10)).date().isoformat(),
        "Probability": 100,
        "Last_Activity_Days__c": 5,
    },
    {
        "Id": "006000000000005",
        "AccountId": "001000000000002",
        "Name": "Globex Compliance Bundle",
        "StageName": "Proposal",
        "Amount": 180_000,
        "CloseDate": (_today() + timedelta(days=60)).date().isoformat(),
        "Probability": 55,
        "Last_Activity_Days__c": 8,
    },
]


CASES = [
    {
        "Id": "500000000000001",
        "AccountId": "001000000000001",
        "Subject": "Integration latency issue",
        "Priority": "High",
        "Status": "Open",
        "Days_Open__c": 6,
    },
    {
        "Id": "500000000000002",
        "AccountId": "001000000000003",
        "Subject": "Data export missing fields",
        "Priority": "High",
        "Status": "Open",
        "Days_Open__c": 12,
    },
    {
        "Id": "500000000000003",
        "AccountId": "001000000000003",
        "Subject": "Login SSO failures",
        "Priority": "High",
        "Status": "Open",
        "Days_Open__c": 4,
    },
    {
        "Id": "500000000000004",
        "AccountId": "001000000000006",
        "Subject": "Onboarding delay",
        "Priority": "Medium",
        "Status": "Open",
        "Days_Open__c": 21,
    },
    {
        "Id": "500000000000005",
        "AccountId": "001000000000006",
        "Subject": "Billing discrepancy",
        "Priority": "High",
        "Status": "Open",
        "Days_Open__c": 9,
    },
    {
        "Id": "500000000000006",
        "AccountId": "001000000000002",
        "Subject": "Feature request: audit export",
        "Priority": "Low",
        "Status": "Closed",
        "Days_Open__c": 0,
    },
]


def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def seed() -> None:
    reset_database()
    with SessionLocal() as session:
        for row in ACCOUNTS:
            session.add(Account(**row))
        for row in CONTACTS:
            session.add(Contact(**row))
        for row in OPPORTUNITIES:
            session.add(Opportunity(**row))
        for row in CASES:
            session.add(Case(**row))
        session.commit()


if __name__ == "__main__":
    seed()
    print("Database seeded successfully.")
