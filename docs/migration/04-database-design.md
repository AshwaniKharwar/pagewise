# Database design

Start with a blank local PostgreSQL database. Read the [14 Prisma models](../../frontend/prisma/schema.prisma) for business rules. Do not import existing rows or run destructive resets. Use SQLAlchemy 2, async Psycopg 3 and Alembic.

| Current models | Proposed tables | Required checks |
|---|---|---|
| User, Account | users, accounts | Unique normalized email and provider identity, role, suspension |
| Session, Verification, PendingSignup | sessions, verifications, pending_signups | Expiry, purpose, attempts, revocation, unique pending email |
| Bot | bots, bot_origins | Owner, unique normalized name, key rotation, suspension, allowed origins |
| KnowledgeSource, KnowledgeChunk | knowledge_sources, knowledge_chunks | Bot, version, content hash, source ordinal, model, vector(1536) |
| Visitor, Conversation | visitors, conversations | Unique bot and visitor token pair, session text, chronological lookup |
| LiveChatRoom, LiveChatMessage | live_chat_rooms, live_chat_messages | Room state, expiry, sender, stable message cursor |
| Subscription, Payment | subscriptions, payments | Provider IDs, billing period, verified status, amounts in paise |

## New records

- **Access.** Store encrypted TOTP enrollment secrets, hashed single-use recovery codes, expiring rate counters and append-only audit events. Index sessions by user and expiry.
- **Processing.** Store jobs with an idempotency key, lease expiry, attempt count, next attempt and safe error summary. Index runnable jobs. Keep storage keys separate from public URLs.
- **Search.** Index bot and active source version, plus a PostgreSQL full-text search column. Compare exact and indexed vector recall before choosing an approximate index.
- **Billing.** Separate provider events, credit reservations, usage periods, grants and AI cost telemetry. Uniqueness on provider event, provider payment and logical exchange IDs prevents duplicate effects. Enforce one active paid mandate per account.

Use UUID primary keys, timezone-aware timestamps, snake_case columns and camelCase Pydantic aliases. Preserve client-generated session and visitor strings. Use foreign keys and owner-scoped joins. Explicitly handle external file deletion and payment retention instead of relying on cascading deletes alone.

## Migration checks

1. Verify the vector extension is available in the selected database. Include extension setup or an explicit prerequisite before vector columns.
2. Apply the reviewed initial schema through a dedicated migration command. Repeat it and confirm the revision remains at the same head.
3. Seed two unrelated owners. Test duplicate keys, cross-owner access, concurrent reservations and deletes during indexing.
4. Rehearse downgrade and reapply on disposable data only. Preserve the previous database and code baseline separately.
