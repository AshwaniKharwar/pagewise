# Current architecture

The [Next.js project](../../frontend/package.json) combines presentation, API handlers and server libraries. Source links throughout this guide describe the pre-migration tree. Refresh them or pin them to the baseline revision when the frontend moves.

| Journey | Entry point | Current dependency to replace |
|---|---|---|
| Sign in | [React auth client](../../frontend/lib/auth-client.ts) | Better Auth session cache, popup and cookie redirects |
| Create bot | [Bot API](../../frontend/app/api/bots/route.ts) | Prisma, plan checks, bot name uniqueness |
| Teach bot | [URL review](../../frontend/components/UrlKnowledgeFlow.tsx) | HTTP and Chromium scraping, per-source indexing during save |
| Ask a question | [Chat handler](../../frontend/app/api/chat/route.ts) | Gemini, hybrid retrieval, streamed response |
| Human support | [Live hub](../../frontend/lib/live-hub.ts) | Process-local room membership, typing and notifications |
| Pay | [Billing](../../frontend/lib/billing.ts) | Razorpay callbacks, payment and access records |
| Administer users | [Admin policy](../../frontend/lib/admin.ts) | Fixed email checks in client and server |

## Baseline evidence

Before changing paths, save a synthetic test account, two owners with distinct bots, overlapping document keywords and one visitor per bot as reproducible fixtures. Use isolated databases. Run both implementations on equivalent fixtures and compare the [route inventory](06-api-migration-map.md). A fresh database means old accounts, embeds and credentials cannot resolve automatically.

This inventory comes from source inspection. Browser traces, provider responses, measured latency and database compatibility still need implementation-time verification.
