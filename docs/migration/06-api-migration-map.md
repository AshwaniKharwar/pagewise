# API migration map

Each row links to one current handler. Use the same path in FastAPI under the indicated feature module. Braces mark parameters. Register fixed paths such as /api/bots/api-keys before ID routes. Preserve OPTIONS behavior with tested CORS handling. The auth wildcard covers many operations and live/ws upgrades to a socket.

| Current path and proposed FastAPI path | Methods | Module |
|---|---|---|
| [`/api/admin/bots/{botId}/conversations/{visitorId}`](<../../botwebai/app/api/admin/bots/[botId]/conversations/[visitorId]/route.ts>) | GET | admin |
| [`/api/admin/bots/{botId}/conversations`](<../../botwebai/app/api/admin/bots/[botId]/conversations/route.ts>) | GET | admin |
| [`/api/admin/bots/{botId}`](<../../botwebai/app/api/admin/bots/[botId]/route.ts>) | GET, PUT | admin |
| [`/api/admin/users/{userId}/plan`](<../../botwebai/app/api/admin/users/[userId]/plan/route.ts>) | PATCH | admin |
| [`/api/admin/users/{userId}`](<../../botwebai/app/api/admin/users/[userId]/route.ts>) | GET, DELETE | admin |
| [`/api/admin/users`](<../../botwebai/app/api/admin/users/route.ts>) | GET | admin |
| [`/api/auth/{auth}`](<../../botwebai/app/api/auth/[...auth]/route.ts>) | GET, POST | auth |
| [`/api/auth/google-code`](<../../botwebai/app/api/auth/google-code/route.ts>) | GET, POST | auth |
| [`/api/auth/otp/signup/request`](<../../botwebai/app/api/auth/otp/signup/request/route.ts>) | POST | auth |
| [`/api/auth/otp/signup/resend`](<../../botwebai/app/api/auth/otp/signup/resend/route.ts>) | POST | auth |
| [`/api/auth/otp/signup/verify`](<../../botwebai/app/api/auth/otp/signup/verify/route.ts>) | POST | auth |
| [`/api/avatar`](<../../botwebai/app/api/avatar/route.ts>) | DELETE | storage |
| [`/api/avatar/upload`](<../../botwebai/app/api/avatar/upload/route.ts>) | POST | storage |
| [`/api/billing/cancel`](<../../botwebai/app/api/billing/cancel/route.ts>) | POST | billing |
| [`/api/billing/history`](<../../botwebai/app/api/billing/history/route.ts>) | GET | billing |
| [`/api/billing`](<../../botwebai/app/api/billing/route.ts>) | GET | billing |
| [`/api/bots/{id}/api-key/regenerate`](<../../botwebai/app/api/bots/[id]/api-key/regenerate/route.ts>) | POST | bots |
| [`/api/bots/{id}`](<../../botwebai/app/api/bots/[id]/route.ts>) | GET, PUT, DELETE | bots |
| [`/api/bots/api-keys`](<../../botwebai/app/api/bots/api-keys/route.ts>) | GET | bots |
| [`/api/bots/check-name/{botName}`](<../../botwebai/app/api/bots/check-name/[botName]/route.ts>) | GET | bots |
| [`/api/bots`](<../../botwebai/app/api/bots/route.ts>) | GET, POST | bots |
| [`/api/chat/{botId}`](<../../botwebai/app/api/chat/[botId]/route.ts>) | OPTIONS, GET | chat |
| [`/api/chat/admin/{botId}`](<../../botwebai/app/api/chat/admin/[botId]/route.ts>) | GET | chat |
| [`/api/chat/admin/{botId}/visitors/{visitorId}`](<../../botwebai/app/api/chat/admin/[botId]/visitors/[visitorId]/route.ts>) | GET | chat |
| [`/api/chat`](<../../botwebai/app/api/chat/route.ts>) | OPTIONS, POST | chat |
| [`/api/chat/visitor/register`](<../../botwebai/app/api/chat/visitor/register/route.ts>) | OPTIONS, POST | chat |
| [`/api/chat/voice`](<../../botwebai/app/api/chat/voice/route.ts>) | OPTIONS, POST | chat |
| [`/api/contact`](<../../botwebai/app/api/contact/route.ts>) | POST | contact |
| [`/api/create-order`](<../../botwebai/app/api/create-order/route.ts>) | POST | billing |
| [`/api/knowledge/{id}`](<../../botwebai/app/api/knowledge/[id]/route.ts>) | GET, DELETE | knowledge |
| [`/api/knowledge/clear`](<../../botwebai/app/api/knowledge/clear/route.ts>) | POST | knowledge |
| [`/api/knowledge/import`](<../../botwebai/app/api/knowledge/import/route.ts>) | POST | knowledge |
| [`/api/knowledge/status`](<../../botwebai/app/api/knowledge/status/route.ts>) | GET | knowledge |
| [`/api/knowledge/sync`](<../../botwebai/app/api/knowledge/sync/route.ts>) | POST | knowledge |
| [`/api/knowledge/upload`](<../../botwebai/app/api/knowledge/upload/route.ts>) | POST | knowledge |
| [`/api/knowledge/url/discover`](<../../botwebai/app/api/knowledge/url/discover/route.ts>) | POST | knowledge |
| [`/api/knowledge/url`](<../../botwebai/app/api/knowledge/url/route.ts>) | POST | knowledge |
| [`/api/knowledge/url/save-batch`](<../../botwebai/app/api/knowledge/url/save-batch/route.ts>) | POST | knowledge |
| [`/api/knowledge/url/scrape-batch`](<../../botwebai/app/api/knowledge/url/scrape-batch/route.ts>) | POST | knowledge |
| [`/api/live/owner-token`](<../../botwebai/app/api/live/owner-token/route.ts>) | GET | live_chat |
| [`/api/live/rooms/{roomId}/accept`](<../../botwebai/app/api/live/rooms/[roomId]/accept/route.ts>) | OPTIONS, POST | live_chat |
| [`/api/live/rooms/{roomId}/expire`](<../../botwebai/app/api/live/rooms/[roomId]/expire/route.ts>) | OPTIONS, POST | live_chat |
| [`/api/live/rooms/{roomId}/messages`](<../../botwebai/app/api/live/rooms/[roomId]/messages/route.ts>) | OPTIONS, POST | live_chat |
| [`/api/live/rooms/{roomId}`](<../../botwebai/app/api/live/rooms/[roomId]/route.ts>) | OPTIONS, GET | live_chat |
| [`/api/live/rooms/{roomId}/suggest`](<../../botwebai/app/api/live/rooms/[roomId]/suggest/route.ts>) | OPTIONS, POST | live_chat |
| [`/api/live/rooms/{roomId}/typing`](<../../botwebai/app/api/live/rooms/[roomId]/typing/route.ts>) | OPTIONS, POST | live_chat |
| [`/api/live/rooms`](<../../botwebai/app/api/live/rooms/route.ts>) | OPTIONS, POST, GET | live_chat |
| [`/api/live/ws`](<../../botwebai/app/api/live/ws/route.ts>) | GET | live_chat |
| [`/api/sentry-example-api`](<../../botwebai/app/api/sentry-example-api/route.ts>) | GET | diagnostics |
| [`/api/verify-payment`](<../../botwebai/app/api/verify-payment/route.ts>) | POST | billing |
| [`/api/webhooks/razorpay`](<../../botwebai/app/api/webhooks/razorpay/route.ts>) | POST | billing |
| [`/api/widget/config/{botName}`](<../../botwebai/app/api/widget/config/[botName]/route.ts>) | OPTIONS, GET | widget |
| [`/api/widget/widget.js`](<../../botwebai/app/api/widget/widget.js/route.ts>) | OPTIONS, GET | widget |

## Contract cases to capture before removing handlers

- **Authentication.** Trace session reads, email login, logout, Google popup, reset request and completion through the actual Better Auth client. Record the concrete paths under the wildcard, redirects, cookies and denial responses. Exercise signup request, resend, verify and subsequent login separately.
- **Bots.** GET returns the owner’s array. POST returns 201 with the bot, 400 for missing fields and 409 for a taken name. Preserve key rotation and case-insensitive lookup.
- **Knowledge.** Preserve multipart uploads and the URL batch shape described in [worker contracts](08-background-workers.md). Test unknown sources and cross-owner deletes.
- **Chat.** Preserve SSE framing and the voice JSON shape in [AI contracts](07-ai-and-rag.md). Scope owner history to the correct bot. Check admin history separately.
- **Live and widget.** Replay the hello handshake, room transitions, polling and visitor registration in [live chat tests](09-live-chat-and-widget.md). Verify the script response is JavaScript.
- **Storage and contact.** Preserve upload response fields used by the UI, 2 MiB logo cap, JPEG, PNG, WebP and GIF. Check owner deletion and use a fake mail sink for contact forms.
- **Payments.** Keep the create-order path even though the response uses subscription_id. Replay both checkout verification and webhook orders against one payment.
- **Diagnostics.** Inventory the Sentry example explicitly. Isolate intentional errors in tests and review removal before exposing any equivalent diagnostic route.
- **Outside /api.** The [raw docs handler](../../botwebai/app/docs/raw/route.ts) serves presentation content and can stay with Next.js. Keep page navigation in the frontend. Remove server data access from it.

Capture status, content type, key casing, nullable fields, error shape, headers and permissions for each method. Normalize timestamps, generated IDs and secrets. Match legacy validation responses instead of accepting FastAPI defaults blindly. Require paired client tests for intentional changes.
