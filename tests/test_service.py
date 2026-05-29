"""Tests for the service layer against a real (temp) SQLite database."""

from __future__ import annotations

import pytest

from url_shortener import service
from url_shortener.service import ShortenerError


def test_create_link_generates_code(session):
    link = service.create_link(session, "https://example.com/page")
    assert link.code
    assert link.target_url == "https://example.com/page"
    assert link.is_custom is False


def test_create_link_normalizes_missing_scheme(session):
    link = service.create_link(session, "example.com")
    assert link.target_url == "https://example.com"


def test_create_link_rejects_bad_url(session):
    with pytest.raises(ShortenerError):
        service.create_link(session, "ftp://example.com")
    with pytest.raises(ShortenerError):
        service.create_link(session, "   ")


def test_custom_alias(session):
    link = service.create_link(session, "https://example.com", alias="my-link")
    assert link.code == "my-link"
    assert link.is_custom is True


def test_duplicate_alias_rejected(session):
    service.create_link(session, "https://a.com", alias="dup")
    with pytest.raises(ShortenerError, match="already taken"):
        service.create_link(session, "https://b.com", alias="dup")


def test_reserved_alias_rejected(session):
    with pytest.raises(ShortenerError, match="reserved"):
        service.create_link(session, "https://a.com", alias="api")


def test_invalid_alias_characters_rejected(session):
    with pytest.raises(ShortenerError):
        service.create_link(session, "https://a.com", alias="bad alias!")


def test_unique_codes_for_sequential_links(session):
    codes = {service.create_link(session, f"https://e.com/{i}").code for i in range(5)}
    assert len(codes) == 5


def test_resolve_records_clicks(session):
    link = service.create_link(session, "https://example.com")
    assert service.resolve(session, link.code) == "https://example.com"
    assert service.resolve(session, link.code, referrer="https://ref.com") == "https://example.com"

    stats = service.get_stats(session, link.code)
    assert stats.total_clicks == 2
    assert stats.last_clicked is not None


def test_resolve_unknown_returns_none(session):
    assert service.resolve(session, "nope") is None


def test_list_and_delete(session):
    service.create_link(session, "https://a.com")
    link_b = service.create_link(session, "https://b.com")
    assert len(service.list_links(session)) == 2

    assert service.delete_link(session, link_b.code) is True
    assert service.delete_link(session, link_b.code) is False
    assert len(service.list_links(session)) == 1


def test_delete_cascades_clicks(session):
    link = service.create_link(session, "https://a.com")
    service.resolve(session, link.code)
    service.delete_link(session, link.code)
    # Recreating and checking stats shows no leftover clicks bleed through.
    new = service.create_link(session, "https://a.com")
    assert service.get_stats(session, new.code).total_clicks == 0
