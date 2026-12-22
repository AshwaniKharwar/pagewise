# BotWebAI local development

Next.js serves the UI. FastAPI handles the local API, including sessions, bot management, chat, billing and admin operations. A separate Python worker processes knowledge imports. PostgreSQL stores application data, vectors, jobs, rate limits and live events.

## First run

Use uv with Python 3.13, Node.js with npm, Chrome and a running native PostgreSQL installation with pgvector available. The local database role must be able to create the vector extension, or a database administrator can enable it first. No Docker is needed.

Run the two createdb commands only for databases that do not yet exist. Reserve both names for disposable local data. Keep the original database separate.

```sh
createdb botweb_dev
createdb botweb_test
make setup
make migrate
make dev
```

In a second terminal run `make worker`. Open [localhost:3000](http://localhost:3000). You can also run `uv run uvicorn app.main:app --reload` in backend and `npm run dev` in frontend. FastAPI loads backend/.env on startup. Restart it after editing the file. Keep GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET there, one assignment per line without trailing commas. Next.js development enables the rewrite to FastAPI on port 8000 for HTTP, streaming and WebSocket traffic. Run migrations separately from server startup.

The shared [plan catalog](backend/app/plans.json) supplies both FastAPI and Next.js. All plans currently use the existing 50-page import ceiling. Change maxImportPages per plan if different limits are agreed. For external embeds, set the bot’s allowed origins as a comma-separated list of exact origins. Leaving this field blank limits the bot to first-party access.

## Local configuration

Setup generates an ignored `backend/.env` with a random signing secret if the file is missing. Sign up with a test address and read its code in `backend/.storage/mail`. Keep the mail directory private. Uploaded files default to `backend/.storage/files`.

See [backend settings](backend/.env.example) for admin bootstrap, Google login, SMTP, Gemini, optional OpenAI, Cloudflare R2 and Razorpay test keys. Set GEMINI_API_KEY for Gemini generation and embeddings. Restart the API and worker after changing settings. The optional site demo requires NEXT_PUBLIC_WIDGET_KEY for the configured site bot. Use NEXT_PUBLIC_R2_PUBLIC_URL for public R2 logos. Keep all private credentials out of the frontend.

## Verification

Run `make test` and `make lint` from the root. The coverage gates require 80% across the backend and 90% each for auth, billing and plans. The test-only GitHub Actions workflow runs on pull requests and manual dispatch. With the local app running and local mail enabled, run the following from the root. The browser test creates a synthetic account and bot in botweb_dev. The benchmark uses botweb_test. Locust reads from the local development API.

```sh
make browser-test
cd backend
uv run python -m tests.benchmark
uv run locust -f tests/locustfile.py --headless -u 10 -r 5 -t 12s --only-summary
```

See the [migration guide](docs/migration/README.md) and [verification results](docs/migration/14-acceptance-checklist.md). Deployment and legacy removal are deferred. The original Next.js handlers and Prisma dependencies remain in the tree. For a legacy comparison use a separate checkout of baseline 4b37c19 with isolated data. Switching the proxy alone does not restore the original frontend. The existing deployment workflow still references the former folder layout and needs review before publication.
