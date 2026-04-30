"""DataSource interface — the seam between Actions and the underlying CRM store."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class WriteNotSupportedError(RuntimeError):
    """Raised when a write is attempted against a read-only data source."""


class DataSource(ABC):
    name: str = "base"

    @abstractmethod
    def find_account_by_name(self, name: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def get_account_by_id(self, account_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def get_all_accounts(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def get_open_cases(self, account_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def get_open_opportunities(self, account_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def find_opportunity_by_name(self, name: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def update_opportunity_stage(self, opportunity_id: str, new_stage: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def record_exists(self, record_id: str) -> bool: ...

    @property
    def supports_writes(self) -> bool:
        return False
