"""Database models (SQLModel tables) for links and their click events."""

# NOTE: deliberately no `from __future__ import annotations` here — SQLModel
# needs real (evaluated) annotations to resolve relationship() targets.

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime:
    """Timezone-aware current UTC time (used as a default factory)."""
    return datetime.now(timezone.utc)


class Link(SQLModel, table=True):
    """A shortened link: one short ``code`` pointing at a ``target_url``."""

    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True, unique=True)
    target_url: str
    created_at: datetime = Field(default_factory=utcnow)
    is_custom: bool = False

    # One link has many click events. cascade delete keeps the table tidy.
    clicks: list["Click"] = Relationship(
        back_populates="link",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class Click(SQLModel, table=True):
    """A single visit to a short link, recorded for analytics."""

    id: Optional[int] = Field(default=None, primary_key=True)
    link_id: int = Field(foreign_key="link.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    referrer: Optional[str] = None

    link: Optional[Link] = Relationship(back_populates="clicks")
