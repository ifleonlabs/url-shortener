# url-shortener

A URL shortener with click analytics — backed by **SQLite via [SQLModel](https://sqlmodel.tiangolo.com/)**, with both a **CLI** ([Typer](https://typer.tiangolo.com/) + [Rich](https://rich.readthedocs.io/)) and a **web UI + redirect server** ([FastAPI](https://fastapi.tiangolo.com/) + a vanilla HTML/CSS/JS frontend). Managed with [uv](https://docs.astral.sh/uv/).

This is project #3 in a series of Python projects, progressing from basic to advanced.

## What this project demonstrates

- A real **database** with SQLModel/SQLite: engine, sessions, table creation
- A **one-to-many relationship** (a link has many click events) with cascade delete
- **Base62 short codes** generated from the row id — unique with no collision checks
- **HTTP redirects** (`307`) and per-visit **click tracking** for analytics
- Custom aliases with validation and reserved-word protection
- The same service layer shared by the CLI and the web API
- A test suite that runs against an isolated temp database (no global state leaks)

## Install & run

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/ifleonlabs/url-shortener.git
cd url-shortener
uv sync
uv run urlshort shorten https://example.com
```

The database is created automatically at `~/.url-shortener/urls.db` on first use.

## CLI usage

```bash
urlshort shorten https://example.com/long/path     # create a short link
urlshort shorten github.com --alias gh             # custom alias
urlshort list                                       # all links + click counts
urlshort info gh                                    # details + stats for one link
urlshort delete gh                                  # delete a link
urlshort stats                                      # summary across all links
urlshort serve                                      # launch the web UI + redirects
```

## Web UI & redirects

```bash
uv run urlshort serve            # via the CLI (--host / --port)
uv run urlshort-web              # standalone entry point
```

Open <http://127.0.0.1:8000> to create and manage links in the browser, then
visit `http://127.0.0.1:8000/<code>` to be redirected (and counted).

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/links` | create (`{ "url": "...", "alias": "..."? }`) |
| `GET`  | `/api/links` | list all links with click counts |
| `GET`  | `/api/links/{code}` | details + stats for one link |
| `DELETE` | `/api/links/{code}` | delete a link |
| `GET`  | `/{code}` | **public redirect** — logs a click, then `307` to the target |

Interactive API docs: <http://127.0.0.1:8000/docs>.

## Configuration

Copy `.env.example` to `.env` (all values optional):

| Variable | Default | Meaning |
|----------|---------|---------|
| `URLSHORT_DATABASE_URL` | `sqlite:///~/.url-shortener/urls.db` | Any SQLAlchemy URL |
| `URLSHORT_BASE_URL` | `http://localhost:8000` | Used when displaying full short links |

## Development

```bash
uv sync                  # install runtime + dev dependencies
uv run pytest            # run the test suite (27 tests, isolated temp DB)
```

## Project layout

```
url-shortener/
├── pyproject.toml           # metadata, deps, entry points
├── main.py                  # run the CLI without installing
├── .env.example             # copy to .env to configure
├── src/url_shortener/
│   ├── config.py            # pydantic-settings (.env / env vars)
│   ├── db.py                # engine, session, init_db (lazy + resettable)
│   ├── models.py            # SQLModel tables: Link + Click (relationship)
│   ├── codec.py             # base62 short-code generation
│   ├── service.py           # business logic over a DB session
│   ├── cli.py               # Typer commands
│   └── web/
│       ├── app.py           # FastAPI: REST API + redirect route
│       └── static/          # index.html, style.css, app.js
└── tests/                   # codec, service, and web/redirect tests
```

## License

MIT
