# Local processing, files and job recovery

Use the native Python worker and PostgreSQL. Hosted dispatch is deferred. Local filesystem and Cloudflare R2 adapters share the same object operations. Separate public images from private originals. Store original names as metadata and generate owner-scoped object keys.

## Proposed contract bridge

- Preserve PDF and TXT multipart clients. Extend the chooser and parser to Markdown, DOCX and CSV. Reject unsupported formats explicitly.
- Keep URL discovery and review. Return urls, then results containing url, title and content. Preserve five-page UI batches and partial review. Accept botId and sources with name and content. Deduplicate before saving.
- Older callers expect a completed indexing attempt and a 201 batch response with saved, syncResults and deduplicatedCount. Test an opt-in asynchronous mode for the updated client. It should return a source and job reference, then expose progress through /api/knowledge/status. Never label a queued item ready. Preserve the original response for callers without the opt-in.
- Retain the current 50-URL discovery ceiling as an initial proposed default until plan-specific caps are defined. Test sitemap filtering, selected pages and manual refresh. Validate public HTTP destinations including redirections, resolved addresses and Chromium subrequests.

## Worker lifecycle

1. Save the original privately. Commit the source and job together. Clean up orphaned objects if the transaction fails.
2. Claim a due job in a short transaction using row locks and SKIP LOCKED. Mark PROCESSING with a time-limited lease. Release the transaction before remote calls.
3. Extract, split, embed and validate. Publish only if the source still exists and the worker owns the current version. Mark READY in the same commit.
4. Return transient failures to RETRYING with bounded backoff. Move exhausted or permanent failures to FAILED with a safe explanation. Recover expired leases. A retry must never double-publish chunks.
5. On permanent deletion, invalidate outstanding work and retry removal of associated objects until confirmed. Test deletion during embedding and reprocessing from retained originals.

Exercise PENDING, PROCESSING, RETRYING, READY and FAILED in the dashboard. Stop the worker halfway through indexing and verify recovery without a second active version.
