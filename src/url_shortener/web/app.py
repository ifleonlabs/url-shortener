"""FastAPI app: a REST API for managing links plus the public redirect route.

Everything goes through the same service layer the CLI uses. Route ordering
matters: the catch-all ``/{code}`` redirect is declared last so it never
shadows the API, docs, or static routes.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlmodel import Session

from .. import service
from ..config import get_settings
from ..db import get_session, init_db
from ..models import Link
from ..service import RESERVED_CODES, ShortenerError

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="url-shortener", description="Shorten URLs, track clicks.", lifespan=lifespan)


# --- schemas ---------------------------------------------------------------
class LinkCreate(BaseModel):
    url: str = Field(..., min_length=1)
    alias: Optional[str] = None


class LinkOut(BaseModel):
    code: str
    short_url: str
    target_url: str
    clicks: int
    is_custom: bool
    created_at: str
    last_clicked: Optional[str] = None


def _out(link: Link, clicks: int, last_clicked=None) -> LinkOut:
    return LinkOut(
        code=link.code,
        short_url=f"{get_settings().base_url}/{link.code}",
        target_url=link.target_url,
        clicks=clicks,
        is_custom=link.is_custom,
        created_at=link.created_at.isoformat(),
        last_clicked=last_clicked.isoformat() if last_clicked else None,
    )


# --- API -------------------------------------------------------------------
@app.post("/api/links", response_model=LinkOut, status_code=201)
def create_link(payload: LinkCreate, session: Session = Depends(get_session)) -> LinkOut:
    try:
        link = service.create_link(session, payload.url, alias=payload.alias)
    except ShortenerError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _out(link, clicks=0)


@app.get("/api/links", response_model=list[LinkOut])
def list_links(session: Session = Depends(get_session)) -> list[LinkOut]:
    return [
        _out(r.link, r.total_clicks, r.last_clicked)
        for r in service.list_links(session)
    ]


@app.get("/api/links/{code}", response_model=LinkOut)
def link_info(code: str, session: Session = Depends(get_session)) -> LinkOut:
    stats = service.get_stats(session, code)
    if stats is None:
        raise HTTPException(status_code=404, detail=f"No link with code {code!r}.")
    return _out(stats.link, stats.total_clicks, stats.last_clicked)


@app.delete("/api/links/{code}", status_code=204)
def delete_link(code: str, session: Session = Depends(get_session)) -> None:
    if not service.delete_link(session, code):
        raise HTTPException(status_code=404, detail=f"No link with code {code!r}.")


# --- frontend + redirect ---------------------------------------------------
@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/{code}", include_in_schema=False)
def redirect(code: str, request: Request, session: Session = Depends(get_session)):
    """Public redirect: send visitors to the target URL and log the click."""
    if code in RESERVED_CODES:
        raise HTTPException(status_code=404, detail="Not found.")
    referrer = request.headers.get("referer")
    target = service.resolve(session, code, referrer=referrer)
    if target is None:
        raise HTTPException(status_code=404, detail=f"No link with code {code!r}.")
    return RedirectResponse(url=target, status_code=307)


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Launch the web server (used by the ``urlshort-web`` entry point)."""
    import uvicorn

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run()
