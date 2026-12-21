# Billing, quotas and grants

Use the [agreed prices and allowances](../../botwebai/fastapi-migration-plan.md#agreed-billing). Keep one backend plan catalog and derive display data from it. Replace rolling-window conversation labels with AI credits and the next reset date.

## Payment lifecycle

1. Resolve the authenticated customer and plan on the server. Reject a second active or pending conflicting mandate. Keep the existing subscription checkout response.
2. Verify checkout and raw-body webhook signatures independently. Require the webhook secret. Correlate provider subscription, payment, expected amount and owner. Record each event once.
3. Apply confirmed access and payment history transactionally. Handle verification and webhook arrival in either order. Reconcile uncertain outcomes before retrying a charge. Send each renewal or cancellation email once.
4. Apply an immediate upgrade only after a supported adjustment succeeds. Otherwise keep the existing term and request fresh authorization at renewal. Confirm the old mandate cannot renew concurrently.
5. Apply downgrade or cancellation at cycle end. Failed renewals enter a three-day grace period. Recover on confirmed payment, otherwise revert to Free. Preserve excess bots and their data in suspended state. Let the user select the active set.

## Quota race test

Reserve one available credit atomically per logical request. Track pending, completed and released reservations. Commit a successful exchange and finalize its credit together. Release failed or abandoned work after checking completion. Replay the same request without charging twice.

With one credit left, submit a text and voice request concurrently. At most one can complete against that balance. Human messages, failed requests and retries must consume zero additional credits. Test renewal and free signup anniversaries at month end with a controlled clock.

## Administrative grants

Store who granted access, reason, effective plan, expiry and revocation separately. Preserve paid access when a grant expires. Exercise current and expired grants against a paid plan. Verify protected accounts, administrator permissions and audit history. Use Razorpay test credentials and synthetic events only.
