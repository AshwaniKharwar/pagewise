# Repository and local development

Proposed layout after moving the existing application. This guide does not create these directories.

```text
frontend/                       Next.js, npm, public/widget.js
backend/
  pyproject.toml  uv.lock  .python-version
  app/
    main.py                     FastAPI composition
    worker.py                   local job runner
    core/                       settings, validation errors, redaction
    db/                         engine, sessions, metadata
    integrations/               Gemini, OpenAI, mail, storage, Razorpay
    modules/                    auth, users, bots, chat, knowledge, rag,
                                live_chat, widget, billing, admin, contact, storage
  migrations/                   Alembic revisions
  tests/                        unit, contract, integration, evaluation, load
tests/e2e/                      browser journeys
Makefile
docs/migration/
```

Use router.py for HTTP translation, service.py for business rules, repository.py for queries, models.py for tables, schemas.py for wire formats and dependencies.py for reusable guards. Add only files the feature needs.

## Proposed commands

| Command | Expected effect |
|---|---|
| `make setup` | Install frontend dependencies with npm ci and backend dependencies with uv sync --locked. Check Python 3.13, native PostgreSQL, pgvector and Playwright browser availability. |
| `make migrate` | Run uv run alembic upgrade head once against the explicitly selected local database. |
| `make dev` | Start npm run dev and uv run fastapi dev app/main.py in their respective directories. |
| `make worker` | Run uv run python -m app.worker from backend. |
| `make lint` | Run frontend lint and type checks, Ruff and Pyright. |
| `make test` | Run isolated backend and frontend tests. Report integration suites skipped for missing test credentials. |

Provide .env.example files with placeholders. Keep a local private storage root outside public files. Use distinct development and test database names. Refuse test resets against an unrecognized target. No Docker dependency.

For local browser tests, use one development origin with forwarding for /api and WebSocket upgrades. Prove cookies, unbuffered streams and upgrades work before switching clients. This is a proposed local setup only.
