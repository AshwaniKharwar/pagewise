# Pagewise

Pagewise lets you turn your website and support documents into an AI assistant for your customers. Import pages and documents such as FAQs, product guides, and policies, then share a chat link or embed a chat widget on your site. When a visitor asks a question, Pagewise searches the assistant's indexed content and uses the relevant passages to generate a reply. If it can't find the information, it can show the contact options you've configured.

[![Pagewise homepage showing a website assistant answering a question with a link to its source](docs/pagewise-homepage.png)](https://pagewise.ashwanikharwar.dev)

## Production

Use the live site to create an assistant, import knowledge, and test the chat widget. [Open Pagewise](https://pagewise.ashwanikharwar.dev)

Vercel hosts the Next.js frontend, FastAPI backend, and Python worker in one project. [Deployment guide](docs/vercel-deployment.md)

## Using Pagewise

1. Sign up and select **Create Assistant** in the dashboard. Give it a name, choose a default language, and set instructions for its tone and scope.
2. Add knowledge by entering a website URL and choosing which discovered pages to import, or by uploading PDF, TXT, Markdown, CSV, or DOCX files. Wait for indexing, then try a question your sources can answer.
3. Share the standalone chat page at `/bot/<assistant-slug>` or copy **Embed Code** from the dashboard and paste it into your website's HTML. For an external embed, add the website's exact origin, such as `https://example.com`, to the assistant's allowed origins.
4. Review visitor messages and replies in **Conversations**. Edit the assistant to update its knowledge, welcome message, suggested questions, or widget appearance. On Pro, you can enable **Human live chat** so visitors can request a person and you can respond from the dashboard.

## Run locally

Install uv with Python 3.13, Node.js 22 with npm, and Chrome. Start a local PostgreSQL server with pgvector available. The local database role must be able to create the vector extension, or a database administrator can enable it first.

Run the two createdb commands only for databases that do not yet exist. Reserve both names for disposable local data. Keep the original database separate.

```sh
createdb pagewise_dev
createdb pagewise_test
make setup
make migrate
```

Add `GEMINI_API_KEY` to `backend/.env` for the default embeddings and AI answers. Then start the app from the repository root.

```sh
make dev
```

Run `make worker` in a second terminal to process knowledge imports. Open [Pagewise at localhost:3000](http://localhost:3000), sign up with a test email address, and look in `backend/.storage/mail` for the verification code.

Next.js serves the UI and forwards `/api` traffic, including streams and WebSockets, to FastAPI on port 8000. FastAPI handles accounts, assistants, conversations, and billing. A separate Python worker processes knowledge imports. PostgreSQL stores application data, embeddings, jobs, rate limits, and live events.

## Local configuration

Setup generates an ignored `backend/.env` with a random signing secret if the file is missing. Keep the local mail directory private. Uploaded files default to `backend/.storage/files`.

Restart the API and worker after editing `backend/.env`. The backend example covers admin bootstrap, Google sign-in, SMTP, optional OpenAI embeddings, Cloudflare R2, and Razorpay test credentials. The frontend example covers the optional site demo widget key and public R2 logo URL. Keep private credentials in the backend. [Backend settings](backend/.env.example) · [Frontend settings](frontend/.env.example)

After editing the backend plan catalog, run `cp backend/app/plans.json frontend/lib/plan-catalog.json` to update the public pricing snapshot. The test suite checks that the two files match. All plans currently allow up to 50 pages per website import. [Plan catalog](backend/app/plans.json)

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

The former Next.js API handlers are available in Git history at `8db85ac`. For legacy comparisons, use a separate checkout of baseline `4b37c19` with its own dependencies and isolated data. Set `LEGACY_FRONTEND_DIR` to its `botwebai` directory for the authenticated comparison script. [Migration guide](docs/migration/README.md) · [Verification results](docs/migration/14-acceptance-checklist.md)
