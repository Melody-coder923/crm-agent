"""DataSource factory based on configuration."""
from __future__ import annotations

from functools import lru_cache

from app.config import get_settings
from app.data_sources.base import DataSource
from app.data_sources.mock_sqlite import MockSQLiteSource


@lru_cache(maxsize=1)
def get_data_source() -> DataSource:
    settings = get_settings()
    if settings.data_source == "salesforce":
        if not (settings.sf_username and settings.sf_password and settings.sf_security_token):
            raise RuntimeError(
                "DATA_SOURCE=salesforce requires SF_USERNAME, SF_PASSWORD, and SF_SECURITY_TOKEN."
            )
        from app.data_sources.salesforce import SalesforceSource

        return SalesforceSource(
            username=settings.sf_username,
            password=settings.sf_password,
            security_token=settings.sf_security_token,
            domain=settings.sf_domain,
        )
    return MockSQLiteSource()


def reset_data_source_cache() -> None:
    """Used by tests to reset the cached data source."""
    get_data_source.cache_clear()
