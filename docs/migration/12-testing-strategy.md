# Testing strategy

Use synthetic fixtures, independent clocks and deterministic provider responses for repeatable comparisons. Run baseline tests before moving code. Track live-provider tests separately from local checks. Record skipped tests explicitly.

| Suite | Tool | Evidence |
|---|---|---|
| Unit and async | pytest, pytest-asyncio | State transitions, permission matrix, expiry boundaries |
| Database | Native PostgreSQL with pgvector | Migration replay, isolation, locking, vector dimensions |
| Contracts | HTTPX and recorded fixtures | Every handler and method mapped, wildcard operations traced |
| Browser | Playwright | Signup, OAuth test flow, MFA, bot creation, import, chat, payment and cancellation |
| Real-time | WebSocket clients and streaming HTTP | Two-process tests, reconnect, timeout, denial and polling |
| Retrieval | Synthetic corpus with expected source IDs | Hit rate, unsupported claims and cross-bot leakage |
| Payments | Razorpay test mode and signed fixtures | Duplicate and delayed events, adjustment fallback, grant expiry |
| Static checks | Ruff, Pyright, frontend lint and types | Clean results with documented exceptions |
| Load | Locust plus WebSocket clients | Latency percentiles, concurrency and failure counts |

Target at least 80% backend line coverage overall and 90% for each of auth, billing and entitlements. Report uncovered critical branches alongside percentages. Run the selected suites locally and plan equivalent GitHub Actions test checks independently of deployment.

## Initial performance benchmarks

| Warm workload | Target |
|---|---:|
| Standard CRUD p95 | < 300 ms |
| Session validation p95 | < 200 ms |
| Retrieval database query p95 | < 300 ms |
| AI first visible token p95 | < 3 s |
| Live message delivery p95 | < 500 ms |
| Concurrent WebSockets | 100 |
| Concurrent AI streams | 20 |
| Server error rate | < 1% |

Run the old and new services on the same machine with equivalent fixtures and concurrency. Warm up before sampling. Record dataset size, test duration, sample count, model, database settings, CPU, memory and connection use. Measure cold starts separately. Report database time without embedding calls, and real first-token time including upstream delays. Never present mock timings as provider performance.

These are comparison targets. Investigate regressions and calibrate thresholds after collecting results. Data leaks, duplicate payments, incorrect credit use and broken critical journeys require fixes regardless of speed.
