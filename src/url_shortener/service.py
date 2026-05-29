"""Business logic for the URL shortener.

Functions here take an open SQLModel ``Session`` so both the CLI and the web
layer can manage transactions however they like, while sharing the same rules.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from sqlmodel import Session, func, select

from . import codec
from .models import Click, Link

# Codes the redirect route must never hand out, since they collide with real
# application paths.
RESERVED_CODES = {
    "api", "static", "docs", "redoc", "openapi.json", "health",
    "favicon.ico", "",
}

_ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class ShortenerError(Exception):
    """Raised for invalid input (bad URL, taken/invalid alias, etc.)."""


@dataclass
class LinkStats:
    link: Link
    total_clicks: int
    last_clicked: Optional[datetime]


def normalize_url(raw: str) -> str:
    """Validate and normalize a target URL, defaulting to https:// if needed."""
    url = raw.strip()
    if not url:
        raise ShortenerError("URL cannot be empty.")
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ShortenerError("Only http and https URLs are supported.")
    if not parsed.netloc:
        raise ShortenerError(f"That doesn't look like a valid URL: {raw!r}")
    return url


def validate_alias(alias: str) -> str:
    """Check a custom alias is well-formed and not reserved."""
    if not _ALIAS_RE.match(alias):
        raise ShortenerError(
            "Alias may only contain letters, numbers, hyphens, and underscores."
        )
    if alias.lower() in RESERVED_CODES:
        raise ShortenerError(f"{alias!r} is reserved and can't be used.")
    return alias


def get_by_code(session: Session, code: str) -> Optional[Link]:
    return session.exec(select(Link).where(Link.code == code)).first()


def create_link(
    session: Session, target_url: str, alias: Optional[str] = None
) -> Link:
    """Create a short link, optionally with a custom alias."""
    url = normalize_url(target_url)

    if alias:
        alias = validate_alias(alias)
        if get_by_code(session, alias):
            raise ShortenerError(f"The alias {alias!r} is already taken.")
        link = Link(code=alias, target_url=url, is_custom=True)
        session.add(link)
        session.commit()
        session.refresh(link)
        return link

    # Auto code: insert to get an id, then derive the code from it.
    link = Link(code="", target_url=url, is_custom=False)
    session.add(link)
    session.commit()
    session.refresh(link)
    link.code = codec.code_for_id(link.id)
    session.add(link)
    session.commit()
    session.refresh(link)
    return link


def resolve(session: Session, code: str, referrer: Optional[str] = None) -> Optional[str]:
    """Look up a code, record a click, and return the target URL (or None)."""
    link = get_by_code(session, code)
    if link is None:
        return None
    session.add(Click(link_id=link.id, referrer=referrer))
    session.commit()
    return link.target_url


def get_stats(session: Session, code: str) -> Optional[LinkStats]:
    link = get_by_code(session, code)
    if link is None:
        return None
    total = session.exec(
        select(func.count()).select_from(Click).where(Click.link_id == link.id)
    ).one()
    last = session.exec(
        select(func.max(Click.created_at)).where(Click.link_id == link.id)
    ).one()
    return LinkStats(link=link, total_clicks=total, last_clicked=last)


def list_links(session: Session) -> list[LinkStats]:
    """Return every link with its click count, newest first."""
    links = session.exec(select(Link).order_by(Link.id.desc())).all()
    return [get_stats(session, link.code) for link in links]


def delete_link(session: Session, code: str) -> bool:
    link = get_by_code(session, code)
    if link is None:
        return False
    session.delete(link)
    session.commit()
    return True
