# BotWebAI frontend

Next.js renders the interface and serves the browser widget. FastAPI owns the application API. The browser uses same-origin /api paths for HTTP, streamed responses and WebSockets.

Run `npm ci` and `npm run dev` here. Start FastAPI separately using the [local setup](../README.md). The default frontend URL is http://localhost:3000 and the default API target is http://127.0.0.1:8000. Set FASTAPI_URL before development startup or build to change the target. The frontend can build from this directory alone.

Keep service credentials in backend/.env. Google login and Razorpay checkout obtain their public identifiers from FastAPI. Optional display settings are in [.env.example](.env.example).

Run `npm test`, `npm run lint` and `npm run build` to verify the UI. The dev and build scripts generate public/docs.txt for the /docs/raw link. The public plan catalog is a checked-in snapshot of the backend catalog. The root test command checks that the two match.
