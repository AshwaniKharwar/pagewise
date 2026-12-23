# Pagewise local development

Next.js serves the UI. FastAPI handles the local API, including sessions, bot management, chat, billing and admin operations. A separate Python worker processes knowledge imports. PostgreSQL stores application data, vectors, jobs, rate limits and live events.

## First run

Use uv with Python 3.13, Node.js with npm, Chrome and a running native PostgreSQL installation with pgvector available. The local database role must be able to create the vector extension, or a database administrator can enable it first. No Docker is needed.

Run the two createdb commands only for databases that do not yet exist. Reserve both names for disposable local data. Keep the original database separate.

```sh
createdb pagewise_dev
createdb pagewise_test
make setup
make migrate
make dev
```

In a second terminal run `make worker`. Open [localhost:3000](http://localhost:3000). You can also run `uv run uvicorn app.main:app --reload` in backend and `npm run dev` in frontend. FastAPI loads backend/.env on startup. Restart it after editing the file. Keep GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET there, one assignment per line without trailing commas. Next.js forwards all /api requests to FastAPI on port 8000 by default for HTTP, streaming and WebSocket traffic. Run migrations separately from server startup.

The shared [plan catalog](backend/app/plans.json) is the source of truth for FastAPI. After changing it, run `cp backend/app/plans.json frontend/lib/plan-catalog.json` to refresh the public pricing snapshot. The test suite checks parity. All plans currently use the existing 50-page import ceiling. Change maxImportPages per plan if different limits are agreed. For external embeds, set the bot’s allowed origins as a comma-separated list of exact origins. Leaving this field blank limits the bot to first-party access.

## Local configuration

Setup generates an ignored `backend/.env` with a random signing secret if the file is missing. Sign up with a test address and read its code in `backend/.storage/mail`. Keep the mail directory private. Uploaded files default to `backend/.storage/files`.

See [backend settings](backend/.env.example) for admin bootstrap, Google login, SMTP, Gemini, optional OpenAI, Cloudflare R2 and Razorpay test keys. Set GEMINI_API_KEY for Gemini generation and embeddings. Restart the API and worker after changing settings. The optional site demo requires NEXT_PUBLIC_WIDGET_KEY for the configured site bot. Use NEXT_PUBLIC_R2_PUBLIC_URL for public R2 logos. Keep all private credentials out of the frontend.

## Migrate an existing FastAPI installation

To rename the existing local databases, stop the API, worker and tests, then run `make rename-local-databases`. Use the same PostgreSQL connection settings you used to create them. This renames `botweb_dev` and `botweb_test` in place and aborts if both the old and new names exist for either database. Update any explicit connection strings to the new names before restarting. `PAGEWISE_DATABASE` is the preferred setting. `BOTWEB_DATABASE` remains supported for existing configuration.

Run `make migrate` before restarting with the new code. Revision `008` moves the site demo to `/bot/pagewise` and keeps `/bot/bot-web-ai` and existing widget snippets working with the same bot ID, key, and visitor history. Resolve any existing `pagewise` slug collision before applying the migration. Keep the same `AUTH_SECRET` and session database so users with existing `botweb_session` cookies receive the new `pagewise_session` cookie when the app checks their session.

## Verification

Run `make test` and `make lint` from the root. The coverage gates require 80% across the backend and 90% each for auth, billing and plans. The test-only GitHub Actions workflow runs on pull requests and manual dispatch. With the local app running and local mail enabled, run the following from the root. The browser test creates a synthetic account and bot in `pagewise_dev`. The benchmark uses `pagewise_test`. Locust reads from the local development API.

```sh
make browser-test
cd backend
uv run python -m tests.benchmark
uv run locust -f tests/locustfile.py --headless -u 10 -r 5 -t 12s --only-summary
```

See the [migration guide](docs/migration/README.md) and [verification results](docs/migration/14-acceptance-checklist.md). FastAPI is the only API implementation. The former Next.js handlers are available in Git history at 8db85ac. Use a separate checkout of baseline 4b37c19 with its own dependencies and isolated data for legacy comparisons. Set LEGACY_FRONTEND_DIR to its botwebai directory for the authenticated comparison script. Deployment remains deferred. The existing deployment workflow still references the former folder layout and requires review before publication.
