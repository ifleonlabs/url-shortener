"""Shared fixtures: every test gets its own isolated SQLite database."""

from __future__ import annotations

import pytest
from sqlmodel import Session

from url_shortener import db


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point the engine at a throwaway SQLite file and create the schema."""
    db_path = (tmp_path / "test.db").as_posix()
    monkeypatch.setenv("URLSHORT_DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("URLSHORT_BASE_URL", "http://testserver")
    db.reset_engine()
    db.init_db()
    yield
    db.reset_engine()


@pytest.fixture
def session():
    """A database session for exercising the service layer directly."""
    with Session(db.get_engine()) as s:
        yield s


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from url_shortener.web.app import app

    with TestClient(app) as c:
        yield c
