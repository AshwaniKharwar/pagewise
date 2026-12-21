# BotWebAI

The Next.js app lives in this directory. Run it locally with `npm ci` and
`npm run dev` after creating a local `.env` file.

## Cloud Run deployment

The [GitHub Actions workflow](../.github/workflows/deploy-cloud-run.yml) builds
and deploys `main` to Cloud Run in `asia-south1`.

| Branch | Service | Image | Public URL | Runtime identity | Environment secret |
| --- | --- | --- | --- | --- | --- |
| `main` | `botwebai` | `botwebai/web` | `https://botwebai.com` | `botwebai-run` | `botwebai-env-prod` |

The Secret Manager secret contains a JSON object of environment variable
names and string values. Cloud Run mounts it at `/secrets/app-env`, and the
container loads it before starting Next.js. Never commit the JSON or local
`.env` files. The runtime identity needs `secretmanager.secretAccessor` on
that secret. Set DATABASE_URL to the Supabase session pooler URL on port 5432
with sslmode=require. The application uses Prisma and Better Auth directly.

For Supabase, the Prisma PostgreSQL adapter uses `verify-full` with the
[Supabase root CA](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt)
in `certs/supabase-root-2021.crt` unless the URL supplies its own `sslrootcert`.
Refresh the certificate before April 26, 2031 or when Supabase rotates it.

## One-time Cloud SQL transfer

Prefer a fresh Supabase project. Unrelated tables are allowed. If the app
tables already exist, they must all be empty and have matching columns.
The transfer then loads data into the existing schema and keeps its constraints.
If the empty tables differ, use `npm run db:transfer -- --cloud-secret --archive-empty`
after completing the checks below. This moves overlapping empty Prisma tables and
shared enum types into `botwebai_empty_backup` and restores the full public schema
in one transaction. Existing policies and triggers stay with the archived tables.
Review access controls before enabling traffic. A populated overlapping table
or existing backup schema stops this operation.

Stop writes to both databases. Use 127.0.0.1:55432 for the local proxy. Disable the Supabase Data API since the app only uses
PostgreSQL. Leave vector uninstalled so the transfer creates it in public.
Do not run Prisma migrations or db push before importing. Install PostgreSQL
client tools at least as new as the source server and use a compatible target.

1. Keep the original proxy URL in CLOUD_SQL_DATABASE_URL in local .env only.
   Set DATABASE_URL to the Supabase session URL from Connect with an encoded
   password. Keep the existing Better Auth secret.
2. Pause all writers including background jobs until cutover. Take a Cloud SQL
   backup. Start the authenticated proxy in another terminal.

   ```sh
   cloud-sql-proxy --run-connection-test --port 55432 halogen-episode-504208-e3:asia-south1:botwebai-prod-db
   ```

3. If the local source password is stale, append `--cloud-secret` to the check and run `npm run db:transfer -- --cloud-secret` for the copy. This requires gcloud access to the latest botwebai-env-prod secret while it still points to Cloud SQL. The script uses its database login in memory through 127.0.0.1:55432.

   Test both connections with `npm run db:transfer -- --check`. Run `npm run db:transfer` from botwebai. Allow local disk space for both
   a compressed archive and plain SQL. Temporary files are removed on exit.
   The command copies public schema objects, rows, embeddings, sequences and
   existing Prisma migration history. It excludes source grants, ownership,
   other schemas, large objects and external storage. It checks table counts
   before committing. If it fails, keep production on Cloud SQL.
4. Test sign-in, existing bots and retrieval locally. Update DATABASE_URL in
   botwebai-env-prod and deploy the updated Cloud Run workflow together.
   Keep the old secret version and Cloud SQL instance for rollback. Verify
   production before resuming writes. Remove the local source URL afterwards.

The workflow uses branch-restricted Workload Identity Federation. The deployer
identity is `botwebai-cloud-run-deploy`. It needs Cloud Run Admin, Artifact
Registry Writer on the `botwebai` repository, and Service Account User on the
runtime identity. Repository variables `NEXT_PUBLIC_GOOGLE_CLIENT_ID` and
`NEXT_PUBLIC_RAZORPAY_KEY_ID` supply production build settings.

The service runs with 2 vCPU, 4 GiB memory, one warm instance, and at most one
instance per revision. This keeps the app's in-memory live chat notifications
on one instance. Chat messages are persisted and clients also poll, so an
instance restart can recover a conversation. Cloud Run imposes a 60-minute
request limit on WebSocket connections; clients reconnect or use polling.

The domain uses a Google Cloud HTTPS load balancer with a serverless NEG for
the Cloud Run service. Its global IP is recorded in `botwebai-cloud-run-ip`
(`136.68.234.24`). The apex A record is managed in Vercel DNS. Cloud Run's direct
domain mapping is unavailable in `asia-south1`.
The service disables the Cloud Run Invoker IAM check so the public site can
receive requests through the load balancer.

After deployment, the workflow checks the homepage, the auth endpoint, and a
database-backed route.

For a manual image build, use `cloudbuild.yaml` with `_IMAGE` and `_APP_URL`
substitutions, plus `_GOOGLE_CLIENT_ID` and `_RAZORPAY_KEY_ID` for production.
For rollback, redeploy a previous image digest to the Cloud Run
service, then check its service URL and public domain.
