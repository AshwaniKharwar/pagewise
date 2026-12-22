> Historical design. Legacy file references describe the tree at 8db85ac. See the [current setup](../../README.md).

# BotWebAI backend migration to FastAPI

Move all backend work to FastAPI with uv while keeping the Next.js frontend. The goals are easier AI development in Python, independent backend releases, better performance and scalability, and simpler maintenance.

## In scope

- FastAPI owns authentication, sessions, database access, AI, live chat, payments and all other backend work.
- Preserve API paths, formats, errors and streaming by default. Document intentional changes to auth, visitor credentials, indexing and billing with paired frontend tests.
- Start with an empty database on Supabase PostgreSQL. Existing accounts, sessions, bots, keys and other records will not transfer. Preserve the existing database unless deletion is separately authorized.
- Keep separate frontend and backend boundaries. Cloud Run remains the future target. The product is in development and has no live customers.

## Current system

The [API directory](../../frontend/app/api) contains 53 route files. [Better Auth](../../frontend/lib/auth.ts) handles sign-in, and the [page redirects](proxy.ts) depend on its cookies. The [database schema](../../frontend/prisma/schema.prisma) links users to bots, subscriptions and payments. The [deployment guide](../../frontend/README.md) describes Cloud Run and Supabase PostgreSQL.

The [widget](../../frontend/public/widget.js) calls both HTTP endpoints and /api/live/ws. Tests must cover both protocols. The [deployment workflow](../../.github/workflows/deploy-cloud-run.yml) currently targets one service.

## Agreed backend design

- Keep one repository. Rename botwebai/ to frontend/ and add backend/ alongside it. Update deployment paths and documentation.
- Use Python 3.13 with uv, pyproject.toml, uv.lock and .python-version.
- Build one FastAPI application with feature modules. Separate HTTP routes, services, database queries, models, validation schemas and dependencies where useful.
- Use SQLAlchemy 2, async Psycopg 3, Alembic, Pydantic 2 and pgvector.
- Refine the 14 existing models selectively. Use snake_case names and UUID primary keys internally. Preserve camelCase responses and string IDs. Keep client-generated chat session IDs and visitor tokens as text.
- Run npm, uv and system PostgreSQL with pgvector locally. No Docker or Compose is needed for local development. Use isolated development and test databases. Use local file storage and a native PostgreSQL job runner.
- Use Ruff, Pyright, pytest, pytest-asyncio, HTTPX, pre-commit and GitHub Actions.

## Authentication and access

The [browser client](../../frontend/lib/auth-client.ts) uses Better Auth for session state. The [signup service](../../frontend/lib/services/otp.ts) verifies a six-digit email code before account creation. [Admin access](../../frontend/lib/admin.ts) depends on one hardcoded email. FastAPI must enforce permissions independently of browser redirects.

### Agreed authentication design

- Replace Better Auth with FastAPI and a thin React adapter. Keep existing paths and payloads for current flows. Use pwdlib with Argon2id, Authlib for Google OAuth and aiosmtplib for SMTP.
- Store sessions in PostgreSQL with HttpOnly cookies and CSRF protection. Allow multiple devices, with a 30-day maximum and 7-day idle timeout. Logout ends the current session. Password reset, suspension and deletion revoke all sessions.
- Require the existing account holder to authenticate before linking a matching Google identity.
- Keep six-digit single-use email codes, valid for ten minutes with five attempts. Store keyed hashes. Require 60 seconds between sends and allow five per email per hour, plus IP limits.
- Use PostgreSQL for shared rate limits across API instances, including auth, chat, voice and scraping.
- Store USER, ADMIN and SUPER_ADMIN roles in PostgreSQL. Users manage their own bots. Admins manage users, bots and subscriptions. Only super admins change admin privileges. Bootstrap the first super admin from the configured verified address.
- Require TOTP and recovery codes for both administrator roles. Add only the UI needed for login, linking, enrollment and recovery. Extend auth contracts where these new steps require it and test the adapter and page redirects together.
- Audit authentication, account and role changes, subscription edits, key regeneration and admin access to conversations. Exclude credentials, codes, tokens, keys and conversation content.

## AI and knowledge

The [retriever](../../frontend/lib/rag/retriever/retriever.ts) combines vector and keyword search. The [runtime defaults](../../frontend/lib/rag/config.ts) use 1,536 dimensions, matching the database. The [RAG guide](../../frontend/lib/rag/README.md) shows a different example. Both [text](../../frontend/app/api/chat/route.ts) and [voice](../../frontend/app/api/chat/voice/route.ts) can send all source text when retrieval returns nothing.

The [website importer](../../frontend/components/UrlKnowledgeFlow.tsx) lets users review selected pages before saving. The [scraper](../../frontend/lib/services/scraper.ts) uses HTTP and Chromium. [Batch saves](../../frontend/app/api/knowledge/url/save-batch/route.ts) wait for indexing attempts and include results in the response.

### Agreed AI design

- Use Gemini for text, voice and embeddings. Default to 1,536-dimensional Gemini embeddings. Keep OpenAI as an optional embedding provider. Verify the chosen Gemini model and output dimensions before creating the index. Track model and dimensions and rebuild vectors when they change.
- Use direct Google and OpenAI Python SDKs behind provider interfaces. Use LangChain for text splitting, SQLAlchemy for retrieval and FastAPI for streaming.
- Merge and deduplicate vector, keyword and contact matches. Answer business questions only from supported information. Allow greetings and offer configured contacts or live support when evidence is missing. Remove the full-source fallback.
- Persist conversations and include recent messages within a token budget, isolated by bot and visitor.
- Accept text PDFs, TXT, Markdown, DOCX and CSV. Update the upload UI. Defer OCR, images and spreadsheets beyond CSV.
- Use HTTPX, Beautiful Soup, lxml and Trafilatura with Playwright fallback. Discover same-site links and sitemap entries. Keep selection and review, enforce plan limits and block internal network access including redirects and browser subrequests.
- Use durable PostgreSQL jobs for extraction, chunking and indexing. Show pending, processing, ready, failed and retrying states with retries. A saved source may still be pending. To preserve compatibility, consider keeping existing endpoints and supporting an opt-in asynchronous response for the updated UI while testing legacy responses separately.
- Refresh manually and re-embed only changed content unless the embedding configuration changes.
- Track model, token use, embedding and voice usage, estimated costs, latency, failures and retries internally by bot and account.

## Live chat, storage and billing

The [live hub](../../frontend/lib/live-hub.ts) stores socket and typing state in process memory. The [widget](../../frontend/public/widget.js) can poll when sockets fail. The [logo upload route](../../frontend/app/api/avatar/upload/route.ts) stores public images in Vercel Blob. Uploaded knowledge needs separate private storage while jobs process it.

The [plan catalog](../../frontend/lib/plans.ts) advertises conversations. The [quota check](../../frontend/lib/entitlements.ts) counts saved exchanges over 30 days. [Checkout](../../frontend/app/api/create-order/route.ts) creates monthly Razorpay subscriptions and only blocks a repeat of the same active plan.

### Agreed live chat and widget design

- Preserve the JavaScript embed and UI. Use SSE for AI text, HTTP for voice, WebSockets for human chat, typing and notifications, and REST polling for recovery.
- Persist messages before using PostgreSQL LISTEN/NOTIFY across instances. Use a dedicated session connection and fetch missed messages on reconnect. Test with visitors and owners on different instances.
- Keep the 30-second acceptance window. If nobody accepts, restore AI help and offer configured contacts.
- Require approved origins for external production embeds, allow multiple domains and keep first-party preview separate. Keep rotatable public bot keys. Issue short-lived visitor credentials for history and rooms. Enforce visitor, bot and IP limits and account quotas.

### Agreed storage

- Use Cloudflare R2 for public logos and avatars and separately protected private originals. Keep extracted text and vectors in PostgreSQL. Process voice temporarily.
- Keep original documents for reprocessing. Delete associated objects when a source, bot or account is permanently deleted. Verify private files cannot be read through public URLs.

### Agreed billing

| Monthly plan | Price | Bots | AI credits | Branding |
|---|---:|---:|---:|---|
| Free | ₹0 | 1 | 100 | Yes |
| Starter | ₹999 | 1 | 1,000 | No |
| Pro | ₹1,999 | 2 | 2,500 | No |

- Count one credit per successful AI text or voice exchange. Exclude failures, duplicate retries and human messages. Reset on renewal or monthly from free signup. Show credits and next reset in the UI.
- The owner confirms no live Razorpay subscriptions. Separate test and live settings. Verify payments and webhook signatures, reconcile failures, prevent duplicate mandates and process each payment once. Keep history and renewal and cancellation emails.
- Activate upgrades after successful payment adjustment where supported. Schedule downgrades and cancellation for period end. Allow three days for failed renewals before reverting to Free. [Razorpay limits subscription updates](https://razorpay.com/docs/payments/subscriptions/update/) for domestic cards. When an adjustment is unsupported, keep paid access through the current period and require new authorization at renewal. Prevent overlapping mandates.
- Let users select active bots after a downgrade. Suspend excess bots without deleting their data and allow reactivation after upgrading.
- Track complimentary admin grants separately with reasons, expiration, revocation and history. Leave Razorpay billing unchanged.

## Implementation and review

Use the [migration guide](README.md) for the [route inventory](06-api-migration-map.md), [phases](13-migration-phases.md) and [acceptance checklist](14-acceptance-checklist.md). Build incrementally and verify locally. Run Alembic once as a dedicated step. Keep the original backend until a single verified switch and a rollback review.

Test every route and critical journey. Target 80% backend line coverage and 90% for authentication, billing and entitlements. Use the [performance targets](12-testing-strategy.md) as benchmarks, not release gates.

## Deferred

Revisit deployment, cloud routing, hosted worker execution, infrastructure, environments, secrets distribution, monitoring and production release procedures in a separate planning session. The current plan covers local work and testing only. No cloud changes or old database deletion are authorized by this plan.
