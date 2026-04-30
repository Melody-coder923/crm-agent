"""Salesforce Developer Edition data source via simple-salesforce.

Read-only by design: write operations are not propagated to the live org.
Use the mock data source to demonstrate write-action guardrails.
"""
from __future__ import annotations

import logging
from typing import Any

from app.data_sources.base import DataSource, WriteNotSupportedError

logger = logging.getLogger(__name__)


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


class SalesforceSource(DataSource):
    name = "salesforce"

    def __init__(
        self,
        username: str,
        password: str,
        security_token: str,
        domain: str = "login",
    ) -> None:
        try:
            from simple_salesforce import Salesforce
        except ImportError as e:
            raise RuntimeError(
                "simple-salesforce is required for the Salesforce data source. "
                "Install it via `pip install simple-salesforce`."
            ) from e

        self._sf = Salesforce(
            username=username,
            password=password,
            security_token=security_token,
            domain=domain,
        )

    @property
    def supports_writes(self) -> bool:
        return False

    def _account_fields(self) -> str:
        return "Id, Name, Industry, AnnualRevenue, OwnerId, CreatedDate, Health_Score__c"

    def _normalize_account(self, record: dict[str, Any]) -> dict[str, Any]:
        return {
            "Id": record.get("Id"),
            "Name": record.get("Name"),
            "Industry": record.get("Industry"),
            "AnnualRevenue": record.get("AnnualRevenue"),
            "Health_Score__c": record.get("Health_Score__c"),
            "OwnerId": record.get("OwnerId"),
            "CreatedDate": record.get("CreatedDate"),
        }

    def find_account_by_name(self, name: str) -> dict[str, Any] | None:
        safe = _escape(name)
        soql = (
            f"SELECT {self._account_fields()} FROM Account "
            f"WHERE Name = '{safe}' LIMIT 1"
        )
        try:
            res = self._sf.query(soql)
            if res["totalSize"] == 0:
                like_soql = (
                    f"SELECT {self._account_fields()} FROM Account "
                    f"WHERE Name LIKE '%{safe}%' LIMIT 1"
                )
                res = self._sf.query(like_soql)
        except Exception as e:
            logger.warning("Salesforce query failed: %s", e)
            return None
        return self._normalize_account(res["records"][0]) if res["totalSize"] > 0 else None

    def get_account_by_id(self, account_id: str) -> dict[str, Any] | None:
        safe = _escape(account_id)
        soql = f"SELECT {self._account_fields()} FROM Account WHERE Id = '{safe}' LIMIT 1"
        try:
            res = self._sf.query(soql)
        except Exception as e:
            logger.warning("Salesforce query failed: %s", e)
            return None
        return self._normalize_account(res["records"][0]) if res["totalSize"] > 0 else None

    def get_all_accounts(self) -> list[dict[str, Any]]:
        soql = f"SELECT {self._account_fields()} FROM Account LIMIT 200"
        try:
            res = self._sf.query(soql)
        except Exception as e:
            logger.warning("Salesforce query failed: %s", e)
            return []
        return [self._normalize_account(r) for r in res.get("records", [])]

    def get_open_cases(self, account_id: str) -> list[dict[str, Any]]:
        safe = _escape(account_id)
        soql = (
            "SELECT Id, AccountId, Subject, Priority, Status FROM Case "
            f"WHERE AccountId = '{safe}' AND Status != 'Closed'"
        )
        try:
            res = self._sf.query(soql)
        except Exception as e:
            logger.warning("Salesforce query failed: %s", e)
            return []
        return [
            {
                "Id": r.get("Id"),
                "AccountId": r.get("AccountId"),
                "Subject": r.get("Subject"),
                "Priority": r.get("Priority"),
                "Status": r.get("Status"),
                "Days_Open__c": None,
            }
            for r in res.get("records", [])
        ]

    def get_open_opportunities(self, account_id: str) -> list[dict[str, Any]]:
        safe = _escape(account_id)
        soql = (
            "SELECT Id, AccountId, Name, StageName, Amount, CloseDate, Probability "
            "FROM Opportunity "
            f"WHERE AccountId = '{safe}' AND IsClosed = false"
        )
        try:
            res = self._sf.query(soql)
        except Exception as e:
            logger.warning("Salesforce query failed: %s", e)
            return []
        return [
            {
                "Id": r.get("Id"),
                "AccountId": r.get("AccountId"),
                "Name": r.get("Name"),
                "StageName": r.get("StageName"),
                "Amount": r.get("Amount"),
                "CloseDate": r.get("CloseDate"),
                "Probability": r.get("Probability"),
                "Last_Activity_Days__c": None,
            }
            for r in res.get("records", [])
        ]

    def find_opportunity_by_name(self, name: str) -> dict[str, Any] | None:
        safe = _escape(name)
        soql = (
            "SELECT Id, AccountId, Name, StageName, Amount, CloseDate, Probability "
            "FROM Opportunity "
            f"WHERE Name = '{safe}' LIMIT 1"
        )
        try:
            res = self._sf.query(soql)
            if res["totalSize"] == 0:
                like_soql = (
                    "SELECT Id, AccountId, Name, StageName, Amount, CloseDate, Probability "
                    "FROM Opportunity "
                    f"WHERE Name LIKE '%{safe}%' LIMIT 1"
                )
                res = self._sf.query(like_soql)
        except Exception as e:
            logger.warning("Salesforce query failed: %s", e)
            return None
        if res["totalSize"] == 0:
            return None
        r = res["records"][0]
        return {
            "Id": r.get("Id"),
            "AccountId": r.get("AccountId"),
            "Name": r.get("Name"),
            "StageName": r.get("StageName"),
            "Amount": r.get("Amount"),
            "CloseDate": r.get("CloseDate"),
            "Probability": r.get("Probability"),
            "Last_Activity_Days__c": None,
        }

    def update_opportunity_stage(self, opportunity_id: str, new_stage: str) -> dict[str, Any] | None:
        raise WriteNotSupportedError(
            "Write operations are disabled in salesforce mode for safety. "
            "Switch DATA_SOURCE=mock to demonstrate write-action guardrails."
        )

    def record_exists(self, record_id: str) -> bool:
        if not record_id:
            return False
        safe = _escape(record_id)
        prefix = record_id[:3]
        sobject_map = {"001": "Account", "003": "Contact", "006": "Opportunity", "500": "Case"}
        sobject = sobject_map.get(prefix)
        if not sobject:
            return False
        try:
            res = self._sf.query(f"SELECT Id FROM {sobject} WHERE Id = '{safe}' LIMIT 1")
            return res["totalSize"] > 0
        except Exception as e:
            logger.warning("Salesforce existence check failed: %s", e)
            return False
