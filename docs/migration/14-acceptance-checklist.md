# Acceptance checklist

Record the tested revision, command, date and evidence for each item. Leave unrun checks open. These are future implementation checks.

## Foundation and contracts

- [ ] Native setup works with npm, uv and system PostgreSQL plus pgvector without Docker.
- [ ] A dedicated Alembic run creates an empty isolated schema. A second run is safe. No original data changes.
- [ ] Every method in all 53 route files has a passing contract case or reviewed disposition. The auth wildcard has separate operation fixtures.
- [ ] Existing browser paths, key casing, errors, preflights and streaming survive. Agreed changes have paired UI tests.

## Identity and isolation

- [ ] Signup, sign-in, explicit Google linking, OTP cooldown, reset and revocation pass.
- [ ] MFA recovery codes cannot be reused. Privilege escalation and cross-owner actions fail.
- [ ] Rate limits hold across processes. Audit tests find no passwords, codes, tokens or message bodies.
- [ ] Widget previews and allowed domains work. Wrong origins, stale keys and unrelated room credentials fail.

## Knowledge and communication

- [ ] Five file formats, reviewed website imports, manual refresh and duplicate sources pass.
- [ ] Private originals cannot be fetched publicly. Deletion cleans up objects even during processing.
- [ ] A crashed worker resumes safely. Invalid dimensions and stale source versions never replace working results.
- [ ] Missing evidence triggers fallback. Voice and text respect bot scope and charge once.
- [ ] Two-process support chat survives reconnect, listener interruption and polling. Timeout restores AI after 30 seconds.

## Payments and quality

- [ ] Test checkout, invalid signatures, duplicate events, renewals, adjustment fallback and grant expiry pass.
- [ ] Cycle resets, failed renewal grace, bot suspension and later reactivation preserve data.
- [ ] Critical browser journeys pass. Record 80% overall and 90% sensitive-module coverage targets against actual results.
- [ ] Record all [performance comparisons](12-testing-strategy.md) including deviations and follow-up measurements.
- [ ] Confirm the isolated local rollback rehearsal. Document remaining provider validation separately.

## Deferred release review

- [ ] Reopen deployment planning before publishing, switching traffic or removing the old backend.
- [ ] Verify recovery assets and the handling of new writes before approving cleanup.
