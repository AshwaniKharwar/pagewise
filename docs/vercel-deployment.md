# Deploy Pagewise on Vercel

Use one Vercel project at the repository root. Vercel Services routes the frontend and API through one HTTPS origin, which Pagewise uses for session cookies and origin checks. A Vercel Daemon runs the existing PostgreSQL job loop independently of web traffic. Services and Daemons are in beta. Ordinary Preview deployments do not start the daemon. [Vercel Services](https://vercel.com/docs/services) · [Vercel Daemons](https://vercel.com/docs/daemons)

| Workload | Source | Deployment |
| --- | --- | --- |
| Frontend | `frontend/` | Next.js service |
| API | `backend/app/main.py` | FastAPI service at `/api/*` |
| Worker | `backend/app/worker.py` | Daemon running `python -m app.worker` |

## 1. Provision PostgreSQL, R2, and email

1. In the Supabase project for Pagewise, open **Connect → Session pooler** and copy the PostgreSQL URL on port `5432`. Fill in the database password, change the scheme to `postgresql+psycopg://`, and require TLS with `sslmode=require`. The API uses PostgreSQL `LISTEN` for live events, which requires a session connection. Create the Pagewise tables in a private schema if the project automatically makes new public tables accessible to the Data API. Choose a Vercel region near the database. The linked deployment uses Seoul (`icn1`). [Supabase PostgreSQL connections](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Supabase Data API controls](https://supabase.com/docs/guides/api/securing-your-api)
2. In Cloudflare R2, create a **private** bucket for documents and a separate bucket for public widget logos. Attach a public domain to the logo bucket, such as `https://assets.example.com`. Create an Object Read & Write token scoped to both buckets, and keep its access key, secret, and S3 endpoint. The API uploads to R2 and the worker reads from that same store. [R2 API tokens](https://developers.cloudflare.com/r2/api/tokens/) · [Public bucket domains](https://developers.cloudflare.com/r2/buckets/public-buckets/)
3. Get a Gemini API key and SMTP credentials. Verify the SMTP sender with your mail provider. Pagewise uses SMTP for signup and password reset, with port `587` for STARTTLS or `465` for TLS. For a new installation, generate an `AUTH_SECRET` with `openssl rand -hex 32`. For an existing FastAPI installation, carry over its signing secret and back up the database before migrating. [SMTP on Vercel](https://vercel.com/kb/guide/sending-emails-from-an-application-on-vercel)

## 2. Apply the database migrations

From the repository root, run this in zsh. Paste the **production** database URL at the hidden prompt. The environment variable takes precedence over the local backend dotenv file and is scoped to this command block. The database role needs permission to enable pgvector, or an administrator can enable it first.

The linked deployment uses the `pagewise_app` role and the private `pagewise` schema, with `extensions` on the role's search path for pgvector. Its local deployment connection is in the ignored `.vercel/pagewise-database.env` file. Use that connection for future Pagewise migrations so Alembic targets the same schema as the API and worker.

```zsh
(
  read -rs 'PAGEWISE_DATABASE?Paste the production PostgreSQL URL: '
  printf '\n'
  [[ -n "$PAGEWISE_DATABASE" ]] || exit 1
  export PAGEWISE_DATABASE
  make migrate
)
```

Check for `008 (head)`. Apply migrations as a release step before deploying code that requires them. [Repository migration notes](../README.md#migrate-an-existing-fastapi-installation)

## 3. Add the Vercel configuration

The repository includes [`vercel.json`](../vercel.json). Set `regions` and the worker instance region to the same location near your database. The first rewrite serves the existing widget script URL through Next.js because the script is stored in `frontend/public/`. The second rewrite sends the remaining API routes, including the WebSocket endpoint, directly to FastAPI. [Services routing](https://vercel.com/docs/services/routing) · [Daemon configuration](https://vercel.com/docs/daemons/config-reference)

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "fluid": true,
  "regions": ["icn1"],
  "services": {
    "frontend": {
      "root": "frontend/",
      "framework": "nextjs"
    },
    "backend": {
      "root": "backend/",
      "framework": "fastapi",
      "entrypoint": "app.main:app"
    }
  },
  "rewrites": [
    {
      "source": "/api/widget/widget.js",
      "destination": { "service": "frontend" }
    },
    {
      "source": "/api/(.*)",
      "destination": { "service": "backend" }
    },
    {
      "source": "/(.*)",
      "destination": { "service": "frontend" }
    }
  ],
  "daemons": {
    "worker": {
      "root": "backend/",
      "entrypoint": "Dockerfile.worker",
      "instances": { "icn1": 1 },
      "resources": { "requests": { "memory": "1Gi" } }
    }
  }
}
```

[`frontend/next.config.ts`](../frontend/next.config.ts) uses the following `beforeFiles` rules. In Vercel project settings, enable access to System Environment Variables so the build receives `VERCEL=1`. [Vercel system environment variables](https://vercel.com/docs/environment-variables/system-environment-variables)

```ts
beforeFiles: [
  ...(process.env.VERCEL === "1"
    ? [{ source: "/api/widget/widget.js", destination: "/widget.js" }]
    : [{ source: "/api/:path*", destination: `${fastapi.origin}/api/:path*` }]),
  { source: "/docs/raw", destination: "/docs.txt" },
],
```

[`backend/Dockerfile.worker`](../backend/Dockerfile.worker) uses `backend/` as its build context. The image installs locked runtime dependencies and copies the application package, including the plan catalog.

```dockerfile
FROM python:3.13-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONUNBUFFERED=1 UV_NO_CACHE=1
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project
COPY app/ app/
CMD ["/app/.venv/bin/python", "-m", "app.worker"]
```

For a local image build from the repository root, run `docker build --platform linux/amd64 -f backend/Dockerfile.worker -t pagewise-worker backend`.

The root [`.vercelignore`](../.vercelignore) keeps local environment files and storage out of CLI uploads. The root `.gitignore` also excludes the CLI's `.vercel/` project metadata. [Vercel upload exclusions](https://vercel.com/docs/deployments/vercel-ignore)

```gitignore
**/.env
**/.env.*
**/.storage/
**/.coverage*
**/.pytest_cache/
**/.ruff_cache/
**/*.tsbuildinfo
frontend/public/docs.txt
/.local/
```

## 4. Link the repository and set the environment

From the repository root, run the following. Select your Vercel team and create or link the Pagewise project. Set the project directory to `./`. If reusing a frontend-only project, clear its old `frontend` Root Directory and any project-wide build, install, or output overrides. Set the Node.js version to 22.x in **Settings → Build and Deployment**, matching the repo's frontend image. [Vercel CLI project linking](https://vercel.com/docs/cli/link) · [Project settings](https://vercel.com/docs/project-configuration/project-settings)

```sh
npx vercel@latest login
npx vercel@latest link
npx vercel@latest project update --framework services
```

In the dashboard, open **Project → Settings → Environment Variables** and add the following to **Production**. In **Domains**, use the assigned project domain or add your custom domain. Substitute your actual origin in both URL settings, with HTTPS and no trailing slash. Use that same origin to test authenticated requests.

| Variable | Value |
| --- | --- |
| `APP_URL`, `NEXT_PUBLIC_APP_URL` | The same origin. The linked project uses `https://pagewise.ashwanikharwar.dev`. |
| `PAGEWISE_DATABASE` | Supabase session-mode `postgresql+psycopg://…` connection string from step 1 |
| `AUTH_SECRET` | Persistent signing secret |
| `PAGEWISE_WORKER_DEADLINES` | `1`, so the daemon checks room deadlines even while the API is idle |
| `GEMINI_API_KEY` | Gemini key used for answers and default embeddings |
| `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | R2 S3 endpoint and scoped credentials |
| `R2_PUBLIC_BUCKET`, `R2_PRIVATE_BUCKET` | The logo and document bucket names |
| `R2_PUBLIC_URL`, `NEXT_PUBLIC_R2_PUBLIC_URL` | The same public logo bucket origin |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_USER`, `SMTP_PASSWORD` | Your verified sender and SMTP settings |

Keep private credentials in the project settings and outside `NEXT_PUBLIC_*` variables. Leave `FASTAPI_URL` and `LOCAL_MAIL` unset on Vercel. Add `ADMIN_EMAIL` before the intended admin first signs up. For billing tests, use Razorpay **test** credentials from the [backend environment example](../backend/.env.example) and point the webhook at `https://pagewise.ashwanikharwar.dev/api/webhooks/razorpay`. The current checkout code requires test-mode keys.

### Google sign-in

Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in Production. In **Google Auth Platform → Clients**, open the matching **Web application** client and add `https://pagewise.ashwanikharwar.dev` to **Authorized JavaScript origins**. Keep any existing entries that other deployments use. Pagewise uses a popup and needs no authorized redirect URI. The app requests `openid`, `email`, and `profile`. [Google client setup](https://developers.google.com/identity/oauth2/web/guides/get-google-api-clientid) · [Popup code flow](https://developers.google.com/identity/oauth2/web/guides/use-code-model)

## 5. Deploy to production

Run from the repository root after setting the environment variables. If using the Git integration for future releases, commit the config, Dockerfile, and Next.js change and connect the repository in **Settings → Git**. Keep your local dotenv files outside the upload and source control.

```sh
npx vercel@latest deploy --prod
```

The first deployment of a new project targets Production. The daemon starts when your deployment becomes active in Production. In the dashboard, open **Daemons → worker** and look for one running instance. On Hobby, a single 1 GiB daemon uses the monthly 420 GB-hour memory quota in about 18 days of continuous operation. Use Pro for an always-on production worker. [Vercel deployments](https://vercel.com/docs/cli/deploying-from-cli) · [Daemon limits and quotas](https://vercel.com/kb/guide/startups-on-vercel-daemons)

## 6. Verify all three workloads

1. **Frontend.** Open your app origin and sign up. Confirm that the verification email arrives and that sign-in opens the dashboard.
2. **Backend.** Run the two requests below with your domain. Health should return `{"healthy":true}`. The widget path should return JavaScript with HTTP 200. After indexing a source, ask a question and check that the response streams.
3. **Worker.** Upload a small TXT file with known content from the dashboard. Wait for its status to reach `READY`, then ask the bot about that content. The dashboard submits uploads with `defer=true`, so this checks the worker, database, R2, and embeddings together. If it stays pending, check the daemon's instance status and logs. If it becomes failed, check Gemini credentials and R2 permissions.
4. **Live chat, if enabled.** Test a Pro bot from the owner and visitor sides. Verify that `/api/live/ws` upgrades, messages arrive, and the client reconnects after a function timeout. With `PAGEWISE_WORKER_DEADLINES=1`, the daemon checks room deadlines even while the API is idle. The API still listens for PostgreSQL live events. [WebSocket support and limits](https://vercel.com/docs/functions/websockets)

```sh
curl -fsS https://YOUR-DOMAIN/api/health
curl -fsSI https://YOUR-DOMAIN/api/widget/widget.js
```

If auth fails with `403 Invalid origin`, compare the browser origin with `APP_URL` and redeploy after fixing it. To test auth in Preview, use a stable preview origin and set matching Preview environment variables against an isolated database. Run the worker locally against that same isolated environment for preview indexing tests.

## Website rendering and large uploads

The native FastAPI setup can fetch plain HTML. Pagewise's JavaScript-rendering fallback runs in the API and needs Chromium plus its Linux libraries. If you depend on that fallback, use a Vercel Container Runtime service for the API. Copy the worker Dockerfile to `backend/Dockerfile.api` and replace its final `CMD` with the instructions below. Leave `BROWSER_CHANNEL` unset so Playwright uses its bundled Chromium. In the root config, replace the backend service with `{ "root": "backend/", "runtime": "container", "entrypoint": "Dockerfile.api" }`. Turn on Fluid compute with Active CPU pricing, check the image against your project's size allowance, and test an import that needs JavaScript before rollout. The Chromium image may require an eligible Large Functions project. [Container Runtime](https://vercel.com/docs/functions/runtimes/container) · [Docker for Python on Vercel](https://vercel.com/kb/guide/vercel-docker-python-apps)

```dockerfile
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
RUN /app/.venv/bin/playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*
EXPOSE 80
CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]
```

Pagewise accepts documents up to 20 MiB, but Vercel Functions default to a 4.5 MB request-body cap, including the multipart envelope. Use small files for launch testing. Preserving the full upload size requires a direct browser-to-object-storage upload flow with a finalize endpoint. Vercel's 20 MiB function opt-in applies to eligible native Python deployments and still counts multipart overhead. [Vercel request body limits](https://vercel.com/docs/functions/limitations#request-body-size)
