# Live chat and widget

Keep [widget.js](../../frontend/public/widget.js) and its embed format. Preserve browser UI, configuration, SSE text, HTTP voice and REST fallback. Check client message names against the [live hub](../../frontend/lib/live-hub.ts) before switching.

## Authorization

An embedded public key identifies a bot. Verify the approved origin and key on registration before issuing short-lived visitor credentials. Scope history, room reads, messages, typing and WebSocket subscriptions to that bot and visitor. Keep first-party previews separate. Refresh expired credentials through authorized registration. Invalidate old keys on rotation. Check the owner session and room ownership independently.

## State and recovery

| Event | Result |
|---|---|
| Visitor requests a person | WAITING with a server deadline 30 seconds later |
| Authorized owner accepts before deadline | Atomically change WAITING to ACTIVE and notify both parties |
| No acceptance in time | EXPIRED, restore AI and offer configured contacts |
| Either party ends support | CLOSED, reject further messages in the ended room |
| Socket disconnects | Reconnect, fetch missed records and resume, or poll REST |

Persist messages before broadcasting their IDs via PostgreSQL NOTIFY. Maintain a dedicated LISTEN connection per active process. Fetch authorized records on notification. Use a stable cursor to replay missed messages and deduplicate overlap. Keep typing ephemeral and expire stale state. Preserve REST typing fallback across processes with shared short-lived state.

## Acceptance

Run two local API processes against one test database. Put the owner on one and the visitor on the other. Test immediate hello, simultaneous accept and expiry, forced disconnect, missed notifications, message ordering and polling without WebSockets. Confirm a second visitor cannot read or write the room. Owner suggestions remain drafts until sent.
