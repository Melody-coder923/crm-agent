"""SQLite-backed mock CRM data source."""
from __future__ import annotations

from typing import Any

from app.data_sources.base import DataSource
from app.db import queries
from app.db.database import SessionLocal


class MockSQLiteSource(DataSource):
    name = "mock"

    @property
    def supports_writes(self) -> bool:
        return True

    def find_account_by_name(self, name: str) -> dict[str, Any] | None:
        with SessionLocal() as s:
            return queries.find_account_by_name(s, name)

    def get_account_by_id(self, account_id: str) -> dict[str, Any] | None:
        with SessionLocal() as s:
            return queries.get_account_by_id(s, account_id)

    def get_all_accounts(self) -> list[dict[str, Any]]:
        with SessionLocal() as s:
            return queries.get_all_accounts(s)

    def get_open_cases(self, account_id: str) -> list[dict[str, Any]]:
        with SessionLocal() as s:
            return queries.get_open_cases(s, account_id)

    def get_open_opportunities(self, account_id: str) -> list[dict[str, Any]]:
        with SessionLocal() as s:
            return queries.get_open_opportunities(s, account_id)

    def find_opportunity_by_name(self, name: str) -> dict[str, Any] | None:
        with SessionLocal() as s:
            return queries.find_opportunity_by_name(s, name)

    def update_opportunity_stage(self, opportunity_id: str, new_stage: str) -> dict[str, Any] | None:
        with SessionLocal() as s:
            return queries.update_opportunity_stage(s, opportunity_id, new_stage)

    def record_exists(self, record_id: str) -> bool:
        with SessionLocal() as s:
            return queries.record_exists(s, record_id)
