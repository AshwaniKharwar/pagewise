# Local execution and deferred infrastructure

Use [native setup](03-project-structure.md). PostgreSQL 18.1 was responding locally during discovery and the pgvector extension files were present. Check extension activation separately in the development and test databases.

| Dependency | Local choice | Check |
|---|---|---|
| PostgreSQL | Separate development and disposable test databases | Migration command reports expected name and revision |
| Object storage | Local files with private and public roots | A public request cannot read a private original |
| Jobs | Python worker and database leases | Stop, restart and recover the same job |
| Real-time events | Two local API processes, dedicated listener sessions | Cross-process delivery and reconnect replay |
| External APIs | Fixtures by default, provider test configurations separately | No live payments or real customer data |
| Browser | Next.js development server plus local API forwarding | Cookie, stream and socket journeys work |

## Deferred decisions

Cloud routing, service sizing, hosted job triggers, environments, infrastructure tooling, secrets distribution, monitoring and release automation belong in a later discussion. No new cloud service or infrastructure tool is selected here.

The existing workflow references the botwebai directory and deploys from main. A directory rename will invalidate that build context. Keep migration work isolated from automatic publication until the deployment plan addresses it. Preserve the old database, source revision and previous images. Do not perform cutover or remove recovery assets as part of local verification.
