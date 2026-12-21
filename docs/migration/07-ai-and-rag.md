# AI and retrieval

Use the [agreed AI design](../../botwebai/fastapi-migration-plan.md#agreed-ai-design). Keep the Gemini model names configurable. Validate 1,536 output dimensions for both document and query embeddings before indexing. Retain OpenAI as an explicit alternative. Never mix indexes across models.

## Index and retrieve

1. Start with the existing recursive splitter settings of 1,000 characters and 150 overlap. Preserve headings, source, page where available and chunk ordinal.
2. Generate embeddings and lexical search data. Compare content hash and pipeline version to avoid redundant work. Build a replacement index before changing active versions.
3. Filter by authorized bot and published version in every query. Run vector and keyword retrieval in parallel, including an extra contact query when appropriate. Deduplicate and rank the top five as a starting point.
4. Bound recent history by a token budget. Treat imported text as reference material. Answer business questions only when supported. On an empty result, offer available contacts or human support. On total search failure, report temporary unavailability. Never send all sources as a fallback.
5. Apply the same grounding policy to voice transcription and owner suggestions. Owner drafts require a human send action.

## Wire checks

For POST /api/chat preserve SSE data records separated by a blank line. A token carries type and text. The final done record carries id, response, createdAt, visitorId and fallbackContacts. A generation failure sends error and closes. Test disconnects and split network packets.

POST /api/chat/voice accepts base64 audioData and mimeType. Return id, transcription, response, createdAt, visitorId and fallbackContacts. Discard temporary audio on success and failure.

Test known facts, conflicting bot data, contact intent, greetings, multilingual follow-ups, missing evidence and unavailable providers. Measure retrieval hits, unsupported answers and first-token time separately. Track token and voice usage, latency, retry count and estimated cost for internal reporting.
