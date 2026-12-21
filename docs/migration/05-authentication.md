# Authentication and authorization

Implement the [agreed policies](../../botwebai/fastapi-migration-plan.md#agreed-authentication-design) in FastAPI. The React adapter replaces [Better Auth hooks](../../botwebai/lib/auth-client.ts), including session refresh after the [Google popup](../../botwebai/lib/auth-social-popup.ts). Remove the Better Auth cookie helper from proxy.ts when the adapter switches.

| Flow | Required result | Negative test |
|---|---|---|
| Signup | Verify a pending signup before creating the user, then log in | Expired, reused and sixth attempts fail |
| Resend | Replace the old code after cooldown | Rapid resends cannot bypass hourly or IP limits |
| Google | Validate the identity, then ask an existing account holder to authenticate before linking | Matching email alone cannot attach an identity |
| Recovery | Consume the valid reset code and invalidate every session | Old cookies and reused codes fail |
| Session | Resolve an opaque HttpOnly cookie to a live database session | Idle, expired, suspended and revoked sessions fail |
| Admin | Require completed TOTP enrollment and challenge before privileged access | Ordinary users and partially authenticated admins receive no admin data |

Store password hashes with Argon2id. Use Authlib for Google and aiosmtplib for mail. Keep provider credentials out of logs. Check CSRF protection for cookie-authenticated state changes. Share rate counters through atomic PostgreSQL updates.

## Browser changes

Preserve email login, signup, reset, Google popup, logout, session refresh and existing dashboard navigation. Add explicit linking confirmation and administrator enrollment, challenge and recovery screens. Keep recovery codes single-use. Update admin navigation to read the verified role. Retain the dashboard edit exception for authorized admins.

Only SUPER_ADMIN can change administrator roles. Bootstrap the configured verified account once. Test that an ordinary admin cannot promote themselves, remove protected administrators or bypass the factor challenge. Audit sensitive changes and conversation access without recording message bodies.
