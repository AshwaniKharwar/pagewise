# Target architecture

Keep the browser experience in Next.js. FastAPI owns permissions, data and integrations. A separate local Python process runs long jobs from the same backend package.

```text
Next.js UI or embedded widget
    │ HTTP, SSE, WebSocket
    ▼
FastAPI routers → feature services → PostgreSQL + pgvector
                       │                 ▲
                       ├─ Gemini         │ claim jobs, commit results
                       ├─ SMTP           │
                       ├─ Razorpay    Python worker → parsers, Chromium, embeddings
                       └─ storage ←──────┘
```

## Trace a document to an answer

1. The authenticated owner selects a PDF. FastAPI verifies ownership and saves a private original.
2. A transaction records the source version and pending job. The updated UI can show progress immediately.
3. The worker extracts, chunks and embeds the document. It publishes a complete version in one transaction.
4. The widget registers a visitor. FastAPI verifies bot scope, reserves a credit and retrieves only that bot’s active chunks.
5. The service streams text and saves the exchange. It finalizes one credit before sending completion. The owner sees usage update once.

## Boundaries

Frontend code may redirect or hide controls. FastAPI authorizes every operation. Keep infrastructure clients behind Python interfaces so local files, fake email, AI fixtures and payment tests work offline. Use PostgreSQL for shared job state, rate limits, quotas and notifications. Keep external calls outside long database transactions.

The existing widget and React client paths are compatibility boundaries. The [route map](06-api-migration-map.md) defines regression cases. Public deployment topology is deferred.
