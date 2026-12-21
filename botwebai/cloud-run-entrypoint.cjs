const fs = require("node:fs");
const appUrl = process.env.APP_URL;

// Each environment has one Secret Manager JSON document mounted by Cloud Run.
// Load it before Next.js imports application modules.
const secretPath = process.env.APP_ENV_SECRET_FILE || "/secrets/app-env";
const secrets = JSON.parse(fs.readFileSync(secretPath, "utf8"));
if (!secrets || Array.isArray(secrets) || typeof secrets !== "object") {
  throw new Error("App environment secret must be a JSON object");
}
for (const [key, value] of Object.entries(secrets)) {
  if (!/^[A-Z][A-Z0-9_]*$/.test(key) || typeof value !== "string") {
    throw new Error(`Invalid app environment secret key: ${key}`);
  }
  process.env[key] = value;
}

if (!process.env.DATABASE_URL || ["localhost", "127.0.0.1", "[::1]"].includes(new URL(process.env.DATABASE_URL).hostname)) {
  throw new Error("Set DATABASE_URL to the remote PostgreSQL connection in Secret Manager");
}

// These URLs follow the deployment target even when the old secret contains
// values from a previous environment.
if (appUrl) {
  process.env.BETTER_AUTH_URL = appUrl;
  process.env.NEXT_PUBLIC_APP_URL = appUrl;
  process.env.ALLOWED_GLOBAL_ORIGIN = appUrl;
}

if (process.env.GOOGLE_CLIENT_ID && !process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID) {
  process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID = process.env.GOOGLE_CLIENT_ID;
}
if (process.env.RAZORPAY_KEY_ID && !process.env.NEXT_PUBLIC_RAZORPAY_KEY_ID) {
  process.env.NEXT_PUBLIC_RAZORPAY_KEY_ID = process.env.RAZORPAY_KEY_ID;
}

require("./server.js");
