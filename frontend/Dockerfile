FROM node:22-bookworm-slim AS build

WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
RUN apt-get update && apt-get install -y --no-install-recommends openssl \
    && rm -rf /var/lib/apt/lists/*

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG NEXT_PUBLIC_GOOGLE_CLIENT_ID
ARG NEXT_PUBLIC_RAZORPAY_KEY_ID
ARG NEXT_PUBLIC_APP_URL
ENV NEXT_PUBLIC_GOOGLE_CLIENT_ID=${NEXT_PUBLIC_GOOGLE_CLIENT_ID} \
    NEXT_PUBLIC_RAZORPAY_KEY_ID=${NEXT_PUBLIC_RAZORPAY_KEY_ID} \
    NEXT_PUBLIC_APP_URL=${NEXT_PUBLIC_APP_URL}
# Better Auth validates that a secret exists while Next.js collects page data.
# This value is used only for the image build; Cloud Run supplies the real secret.
RUN AUTH_SECRET=build-only-placeholder-change-at-runtime-2026 npm run build \
    && rm -rf .next/cache

FROM node:22-bookworm-slim AS runtime

WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=8080 \
    HOSTNAME=0.0.0.0 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN apt-get update && apt-get install -y --no-install-recommends openssl \
    && rm -rf /var/lib/apt/lists/*

# Crawlee launches Chromium for sites that need JavaScript to render.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund \
    && npx playwright install --with-deps chromium \
    && chmod -R a+rX /ms-playwright

COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
COPY --from=build /app/node_modules/.prisma ./node_modules/.prisma
COPY cloud-run-entrypoint.cjs ./cloud-run-entrypoint.cjs
COPY certs/supabase-root-2021.crt ./certs/supabase-root-2021.crt
RUN mkdir -p /app/.next/cache && chown -R node:node /app/.next

USER node
EXPOSE 8080
CMD ["node", "cloud-run-entrypoint.cjs"]
