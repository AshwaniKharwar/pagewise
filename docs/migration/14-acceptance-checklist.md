# Acceptance checklist

## Phase 9 local results, 2026-12-22

These checks ran on the Phase 9 working tree based on 8d66549. Open items below include partially verified scenarios. See the [quickstart](../../README.md) for commands.

- `make test` passed 35 pytest cases and four Node tests. Backend line coverage was 90.08% overall, 96% for auth, 99% for billing and 100% for plans. Worker entry point coverage was 58%.
- `make lint` passed Ruff formatting and lint, Pyright, TypeScript and ESLint with 33 ESLint warnings.
- The contract test checked 74 HTTP probes against baseline status and top-level JSON shape where applicable. The diagnostics endpoint now returns 403 and unsigned Razorpay callbacks return 400. The remaining probe is a WebSocket handshake covered separately. Empty probes do not establish full response parity.
- Chrome passed signup, local email verification, sign-in and dashboard checks. Browser requests created a bot, retrieved widget config, connected an owner WebSocket and received a completed SSE greeting through Next.js. The suite also tested live messaging with two API processes.
- On a disposable PostgreSQL database, Alembic upgraded to head, downgraded to base, upgraded twice and reported revision 006. The original database was untouched.
- `uv run python -m tests.benchmark` measured warm p95 across 50 samples per operation. Session validation took 4.78 ms, listing one bot took 5.95 ms and vector retrieval over 100 rows took 2.74 ms. With 100 WebSockets, 500 deliveries had a p95 of 79.58 ms. Twenty concurrent local greeting streams completed without model calls.
- Locust recorded 470 requests and zero failures over 12 seconds with 10 users on session and bot-name reads. These local measurements lack a matched legacy load run, cold starts and resource profiling.
- Live Google OAuth, SMTP, Gemini, OpenAI, Cloudflare R2 and Razorpay sandbox journeys remain unverified. Provider fixtures and local substitutes cannot validate live answer quality, first-token latency, concurrent model capacity or checkout behavior. Hosted CI and deployment were not run.

## Foundation and contracts

- [x] Native setup works with npm, uv and system PostgreSQL plus pgvector without Docker.
- [x] A dedicated Alembic run creates an empty isolated schema. A second run is safe. No original data changes.
- [ ] Every method in all 53 route files has a passing contract case or reviewed disposition. The auth wildcard has separate operation fixtures.
- [ ] Existing browser paths, key casing, errors, preflights and streaming survive. Agreed changes have paired UI tests.

## Identity and isolation

- [ ] Signup, sign-in, explicit Google linking, OTP cooldown, reset and revocation pass.
- [ ] MFA recovery codes cannot be reused. Privilege escalation and cross-owner actions fail.
- [ ] Rate limits hold across processes. Audit tests find no passwords, codes, tokens or message bodies.
- [ ] Widget previews and allowed domains work. Wrong origins, stale keys and unrelated room credentials fail.

## Knowledge and communication

- [ ] Five file formats, reviewed website imports, manual refresh and duplicate sources pass.
- [ ] Private originals cannot be fetched publicly. Deletion cleans up objects even during processing.
- [ ] A crashed worker resumes safely. Invalid dimensions and stale source versions never replace working results.
- [ ] Missing evidence triggers fallback. Voice and text respect bot scope and charge once.
- [ ] Two-process support chat survives reconnect, listener interruption and polling. Timeout restores AI after 30 seconds.

## Payments and quality

- [ ] Test checkout, invalid signatures, duplicate events, renewals, adjustment fallback and grant expiry pass.
- [ ] Cycle resets, failed renewal grace, bot suspension and later reactivation preserve data.
- [ ] Critical browser journeys pass. Record 80% overall and 90% sensitive-module coverage targets against actual results.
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
