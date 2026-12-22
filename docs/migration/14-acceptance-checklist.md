# Acceptance checklist

## Initial Phase 9 results at c3e6c09, 2026-12-22

These checks ran on the Phase 9 working tree based on 8d66549. Open items below include partially verified scenarios. See the [quickstart](../../README.md) for commands.

- `make test` passed 35 pytest cases and four Node tests. Backend line coverage was 90.08% overall, 96% for auth, 99% for billing and 100% for plans. Worker entry point coverage was 58%.
- `make lint` passed Ruff formatting and lint, Pyright, TypeScript and ESLint with 33 ESLint warnings.
- The contract test checked 74 HTTP probes against baseline status and top-level JSON shape where applicable. The diagnostics endpoint now returns 403 and unsigned Razorpay callbacks return 400. The remaining probe is a WebSocket handshake covered separately. Empty probes do not establish full response parity.
- Chrome passed signup, local email verification, sign-in and dashboard checks. Browser requests created a bot, retrieved widget config, connected an owner WebSocket and received a completed SSE greeting through Next.js. The suite also tested live messaging with two API processes.
- On a disposable PostgreSQL database, Alembic upgraded to head, downgraded to base, upgraded twice and reported revision 006. The original database was untouched.
- `uv run python -m tests.benchmark` measured warm p95 across 50 samples per operation. Session validation took 4.78 ms, listing one bot took 5.95 ms and vector retrieval over 100 rows took 2.74 ms. With 100 WebSockets, 500 deliveries had a p95 of 79.58 ms. Twenty concurrent local greeting streams completed without model calls.
- Locust recorded 470 requests and zero failures over 12 seconds with 10 users on session and bot-name reads. These local measurements lack a matched legacy load run, cold starts and resource profiling.
- Live Google OAuth, SMTP, Gemini, OpenAI, Cloudflare R2 and Razorpay sandbox journeys remain unverified. Provider fixtures and local substitutes cannot validate live answer quality, first-token latency, concurrent model capacity or checkout behavior. Hosted CI and deployment were not run.

## Current local acceptance

The follow-up checks below supersede the initial numbers. Check marks cover local fixtures and the stated browser journeys. External integrations still require separate validation. The [phase tracker](13-migration-phases.md) lists the outstanding work.

## Foundation and contracts

- [x] Native setup works with npm, uv and system PostgreSQL plus pgvector without Docker.
- [x] A dedicated Alembic run creates an empty isolated schema. A second run is safe. No original data changes.
- [x] Every method in all 53 route files has a passing contract case or reviewed disposition. The auth wildcard has separate operation fixtures.
- [x] Verify browser signup, dashboard, chat, widget, billing, preflight and streaming paths. Check empty-request statuses and JSON keys against the original handlers.
- [ ] Verify the provider-backed flows end to end, including Google login and Razorpay checkout in a browser.

## Identity and isolation

- [x] Signup, sign-in, explicit Google linking, OTP cooldown, reset and revocation pass.
- [x] MFA recovery codes cannot be reused. Privilege escalation and cross-owner actions fail.
- [x] Rate limits hold across processes. Audit tests find no passwords, codes, tokens or message bodies.
- [x] Widget previews and allowed domains work. Wrong origins, stale keys and unrelated room credentials fail.

## Knowledge and communication

- [x] Five file formats, reviewed website imports, manual refresh and duplicate sources pass.
- [x] Private originals cannot be fetched publicly. Deletion cleans up objects even during processing.
- [x] A crashed worker resumes safely. Invalid dimensions and stale source versions never replace working results.
- [x] Missing evidence triggers fallback. Voice and text respect bot scope and charge once.
- [x] Two-process support chat survives reconnect, listener interruption and polling. Timeout restores AI after 30 seconds.

## Payments and quality

- [x] Test checkout, invalid signatures, duplicate events, renewals, adjustment fallback and grant expiry pass.
- [x] Cycle resets, failed renewal grace, bot suspension and later reactivation preserve data.
- [x] Critical browser journeys pass. Record 80% overall and 90% sensitive-module coverage targets against actual results.
- [ ] Record all [performance comparisons](12-testing-strategy.md) including deviations and follow-up measurements.
- [x] Confirm the isolated local rollback rehearsal. Document remaining provider validation separately.

## Deferred release review

- [ ] Reopen deployment planning before publishing, switching traffic or removing the old backend.
- [ ] Verify recovery assets and the handling of new writes before approving cleanup.

## Follow-up verification on 2026-12-22

### Phase 1 comparison

Ran `cd backend && uv run python -m tests.compare` against baseline 4b37c19 with botweb_legacy on localhost:3141 and c3e6c09 through the local Next.js proxy on localhost:3000. Both ran on this machine with no session cookie and empty sign-in input. Each operation used one first request followed by 50 sequential requests. All statuses matched.

| Request | Status | Legacy warm p95 (ms) | FastAPI via Next warm p95 (ms) |
|---|---:|---:|---:|
| Session | 200 | 15.44 | 7.98 |
| Bot list | 401 | 5.89 | 4.86 |
| Email sign-in | 400 | 16.07 | 8.57 |

First requests in the same order took 6201.60, 1018.81 and 16.01 ms on the legacy server and 89.04, 6.40 and 8.38 ms on the candidate. The legacy development server compiled routes on demand while the candidate server was already running. These figures cannot establish a cold-start improvement or authenticated throughput.


### Authenticated comparison

Ran `uv run python -m tests.compare_authenticated` from backend with synthetic one-bot accounts. The script creates random test identities and deletes its own accounts after the run. Use the baseline Next.js tree with its migrated botweb_legacy database on port 3141. For the candidate use a disposable frontend copy with LOCAL_FASTAPI=1 on port 3142 forwarding to a test API on 18127 with APP_URL=http://localhost:3142 and botweb_test. Use independent temporary signing secrets. Both Next.js development servers started with fresh build directories. Each read used one initial request followed by 50 sequential requests. The code under test was the Phase 9 follow-up working tree based on 45d0392.

| Operation | Legacy first (ms) | Candidate first (ms) | Legacy warm p95 (ms) | Candidate warm p95 (ms) |
|---|---:|---:|---:|---:|
| Sign in | 7329.93 | 148.42 | — | — |
| Session | 22.84 | 10.15 | 18.33 | 5.87 |
| Bot list | 1996.17 | 14.61 | 16.73 | 6.14 |

Initial requests include on-demand development compilation. These timings describe this local environment only.

### Phase 2–9 verification

- `make test` passed 57 pytest cases and four Node tests. Coverage was 90.50% overall, 96% auth, 96% billing, 100% plans, 92% bots, 93% knowledge, 96% retrieval, 94% chat, 84% live, 89% admin, 89% storage, 87% usage, 61% scraping and 58% worker. Browser extraction and worker exception paths still have limited coverage. Pytest reported one optional urllib3 SOCKS warning. Ruff, Pyright and TypeScript passed. ESLint reported 33 warnings and no errors.
- Rehearsed upgrade, downgrade to base and two upgrades on a new temporary database. Both current and heads showed 007. Migration 007 adds file digests, pipeline version and chunk page and heading metadata. Run `make migrate` on existing local development databases.
- The auth and admin tests exercise shared PostgreSQL throttling across processes, OTP replay, reset, existing sessions, MFA recovery, role boundaries and redacted audit events. Widget tests cover key rotation, stale credentials and unapproved origins.
- Tests upload and index text PDF, DOCX, CSV, TXT and Markdown. A worker process exits after claiming a job. Recovery reclaims an expired lease, publishes once, rejects superseded results and respects deletion during embedding. Concurrent duplicate batches create one source. The shared plan catalog uses the existing 50-page ceiling for every tier until product-specific values are selected.
- Deterministic retrieval returned three of three expected results across English, Hindi and contact intent, with no conflicting cross-bot results. Unknown queries and incompatible model versions returned no hits. Real model grounding, unsupported-answer rate and voice quality remain unmeasured.
- Live tests use two API processes, including a listener-disabled owner, reconnect replay and REST recovery. A real 30-second unanswered room emits an expiry event and AI chat resumes. Tests also cover invalid room credentials and denial after closure.
- Synthetic Razorpay callbacks run in both orders. Tests cover duplicate and mismatched payments, renewal, grace, adjustment fallback, January 31 anniversaries, paid access after grant expiry, preferred bot reactivation and concurrent text and voice requests against one remaining credit.
- `make browser-test` passed in Chrome through Next.js with a private local mail spool. The test covers signup, sign-in, dashboard, bot creation, owner handshake, SSE, chat UI with no knowledge, a separate-origin embedded widget, visitor registration, restored history, the billing reset and usage display, and logout. It creates synthetic local accounts and bots. No real payment or model call is involved.
- The final `tests.benchmark` run measured 50 warm samples each for sessions (3.50 ms p95), bot listing (5.89 ms) and 100-row vector search (4.97 ms). Twenty simultaneous greeting streams completed. Across 100 sockets and 500 deliveries p95 was 301.57 ms, below 500 ms but higher than the initial run. Sockets now recheck bot access during delivery. The API process used 75.1% CPU during the socket interval and 108.2 MiB RSS at the end. The test database had seven connections at that snapshot. PostgreSQL used 128 MB shared buffers, 100 maximum connections and pgvector 0.8.1. Locust logged 543 requests and zero failures in 12 seconds with 10 users.
- The pull-request workflow is test-only. Its YAML parsed locally. Hosted execution remains unverified. Live Google, SMTP, R2, Gemini, optional OpenAI and Razorpay test credentials were absent from the backend configuration. Real generation latency and 20 concurrent upstream model streams remain open. No deployment workflow was changed.
