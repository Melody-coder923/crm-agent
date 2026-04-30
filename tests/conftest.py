"""Shared pytest fixtures."""
from __future__ import annotations

import os
import tempfile

import pytest

os.environ.setdefault("DATA_SOURCE", "mock")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mktemp(suffix='.db')}")


@pytest.fixture(scope="session", autouse=True)
def _seed_db():
    from app.db.seed import seed

    seed()
    yield
