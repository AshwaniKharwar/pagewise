# Migration phases

Implement one verified slice at a time. The original paths below are relative to botwebai/ except where noted. Python modules live under backend/app/. Follow the [API map](06-api-migration-map.md) for the methods in each phase. Checked items indicate local implementation and verification. Provider checks use fixtures unless explicitly identified as live. See the [verification record](14-acceptance-checklist.md) for scope and outstanding checks.

## 1. Baseline and foundation

**Depends on** No prerequisites.  
**Current code** `botwebai/app/api, prisma/schema.prisma, package.json`  
**Target** `frontend/, backend/app/db, backend/migrations, Makefile`

- [x] Capture all method fixtures and existing timings before moving files. Record the baseline revision and keep the original database isolated.
- [x] Plan the folder move, uv lockfile, quality tools, native setup and dedicated migration command.
- [x] Compare login and bot list fixtures. Apply the initial revision twice to a blank test database and verify one head.

**Risk and recovery** — A path rename affects the current build. Keep changes isolated and return to the baseline tree if the harness fails.

## 2. Identity and first authenticated read

**Depends on** 1.  
**Current code** `lib/auth*.ts, proxy.ts, app/(auth), app/api/bots`  
**Target** `modules/auth, users, bots and React session adapter`

- [x] Port OTP signup, Google linking, reset, session rules, role checks and administrator MFA.
- [x] Expose owner-scoped GET /api/bots and switch the local browser session adapter.
- [x] Use two accounts. Each sees only its bots. Verify signup, sign-out, revocation, invalid codes and administrator recovery.

**Risk and recovery** — Cookie mismatches can cause redirect loops. Switch the adapter and auth routes back together against the isolated baseline.

## 3. Bot management and files

**Depends on** 2.  
**Current code** `app/api/bots, app/api/avatar, lib/widget-logo-blob-server.ts`  
**Target** `modules/bots, storage, billing/entitlements and integrations/storage`

- [x] Implement owner checks, free limits, bot CRUD, unique names, origin list and key rotation.
- [x] Implement local public and private storage interfaces plus the R2 adapter contract.
- [x] Test 201 creation, 409 conflicts, plan denial, upload size and deletion using separate owners.

**Risk and recovery** — Orphaned files require tracked cleanup. Stop writes and retain the object inventory before reverting.

## 4. Knowledge and background jobs

**Depends on** 3.  
**Current code** `app/api/knowledge, components/UrlKnowledgeFlow.tsx, lib/rag`  
**Target** `modules/knowledge, rag, worker.py`

- [x] Port reviewed imports, document parsing, job claims and versioned Gemini indexing.
- [x] Add progress and retry UI with compatibility tests for callers waiting on indexing.
- [x] Upload a fixture, restart a worker and retrieve the expected chunk exactly once. Confirm deletion prevents republishing.

**Risk and recovery** — A stale worker can overwrite content. Stop the worker and restore the last complete index version.

## 5. AI chat and voice

**Depends on** 4.  
**Current code** `app/api/chat, lib/gemini.ts, lib/fallback-contact.ts`  
**Target** `modules/chat, integrations/ai and usage ledger`

- [x] Implement registration, credential validation, hybrid retrieval, scoped history and credit reservations.
- [x] Port SSE token, done and error frames and voice JSON. Record provider usage separately.
- [x] Replay text and voice requests with known and missing evidence. Verify no full-context fallback or duplicate credit.

**Risk and recovery** — Interrupted streams leave uncertain completion. Reconcile reservations before replaying a request.

## 6. Live support and widget

**Depends on** 5.  
**Current code** `public/widget.js, app/api/live, lib/live-hub.ts`  
**Target** `modules/live_chat, widget and widget client`

- [x] Keep embed paths and add short-lived visitor authorization. Implement room state and owner drafts.
- [x] Add shared notifications, replay cursors, timeout fallback and reconnect handling.
- [x] Run a visitor and owner on different local processes. Verify polling fallback and denial for unrelated users.

**Risk and recovery** — Lost notifications must not lose messages. Disable socket delivery locally and verify persisted REST recovery.

## 7. Billing and entitlements

**Depends on** 3 and 5.  
**Current code** `app/api/billing, create-order, verify-payment, webhooks/razorpay, lib/plans.ts`  
**Target** `modules/billing and integrations/razorpay`

- [x] Implement verified events, recurring access, cycle counters, failure grace, downgrade selection and grants.
- [x] Update pricing labels and show next reset. Handle unsupported upgrades at renewal.
- [x] Replay callbacks in both orders and test simultaneous last-credit requests. One payment grants access once.

**Risk and recovery** — Do not replay charges to repair state. Pause processing, preserve the event ledger and reconcile with test records.

## 8. Admin, contact and remaining contracts

**Depends on** 2, 6 and 7.  
**Current code** `app/api/admin, app/api/contact, lib/admin.ts, app/admin`  
**Target** `modules/admin, contact, audit services and role-aware UI`

- [x] Port administrator reads and writes, protected accounts, grant management and audit history.
- [x] Port contact email and close every outstanding inventory row including diagnostics.
- [x] Verify role boundaries, audit redaction, contact validation and the remaining method fixtures.

**Risk and recovery** — Privilege mismatches require disabling the affected action and correcting the backend check before reopening it.

## 9. Local integration and performance

**Depends on** 1–8.  
**Current code** `All existing UI journeys and route fixtures`  
**Target** `backend/tests, tests/e2e and load scenarios`

- [x] Run local contract, database, browser, retrieval evaluation and provider fixture suites. Record skipped checks explicitly.
- [ ] Validate live provider integrations, generation quality and real first-token latency with approved test credentials.
- [x] Compare matched unauthenticated requests and collect coverage by feature.
- [x] Compare fresh development servers and authenticated reads using equivalent synthetic one-bot accounts.
- [x] Record local evidence and gaps in the acceptance checklist. Rehearse the local proxy switch and database recovery using disposable data.

**Risk and recovery** — On failure, restore the affected local clients and handlers together. Keep the original database untouched.

## 10. Future switch and cleanup

**Depends on** 9 and a separate deployment decision.  
**Current code** `Legacy Next.js handlers, Prisma, server libraries and dependencies`  
**Target** `Verified frontend and backend packages`

- [ ] After the later release review, retain a source tag, prior images and data recovery plan before one coordinated switch.
- [x] Removed local Next.js API handlers, Prisma, Better Auth server code and backend dependencies by explicit request. The release review remains deferred.
- [ ] Rebuild the frontend independently. Repeat critical journeys and verify no browser bundle contains backend credentials.

**Risk and recovery** — If new writes exist, reconcile them before reverting to an incompatible old backend. Execution of this phase is deferred.

