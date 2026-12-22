# BotWebAI migration guide

Move backend behavior from Next.js to one modular FastAPI application managed by uv. Keep Next.js for presentation and use a separate Python worker for knowledge processing. Start with fresh local data and preserve the existing database. The [decision brief](decision-brief.md) records agreed scope.

## Implementation status

FastAPI handles all API, auth, billing, database, knowledge and live support operations. Next.js forwards /api requests and serves UI assets. The legacy handlers and database tools were removed locally by request. Historical source links in these planning notes refer to commit 8db85ac. Deployment remains deferred.

## How to use this plan

Start with [phase 1](13-migration-phases.md) to capture existing behavior before renaming files. Prove signup and an owner-only bot list against native PostgreSQL before building out the remaining features. Track evidence in the [acceptance checklist](14-acceptance-checklist.md).

The migration preserves client paths by default. It also changes authentication, visitor permissions, indexing status, answer fallback and billing rules. Test these intentional differences alongside the updated frontend. The React adapter, widget and dashboard will need targeted edits.

## Reading order

1. [Current architecture](01-current-architecture.md)
2. [Target architecture](02-target-architecture.md)
3. [Repository and local development](03-project-structure.md)
4. [Database design](04-database-design.md)
5. [Authentication and authorization](05-authentication.md)
6. [API migration map](06-api-migration-map.md)
7. [AI and retrieval](07-ai-and-rag.md)
8. [Local processing, files and job recovery](08-background-workers.md)
9. [Live chat and widget](09-live-chat-and-widget.md)
10. [Billing, quotas and grants](10-billing.md)
11. [Local execution and deferred infrastructure](11-local-development.md)
12. [Testing strategy](12-testing-strategy.md)
13. [Migration phases](13-migration-phases.md)
14. [Acceptance checklist](14-acceptance-checklist.md)

## Review boundaries

Phases 1–9 cover incremental local implementation and verification. Phase 10 records the intended eventual switch and cleanup. Deployment planning and execution are deferred. The existing automatic build references the former folder name.

The planning chapters record the original design. For the implemented local setup see the [quickstart](../../README.md). The [verification record](14-acceptance-checklist.md) distinguishes local evidence from outstanding checks. The implementation uses async SQLAlchemy Core with parameterized SQL, environment variables and modules under `backend/app/modules`.
