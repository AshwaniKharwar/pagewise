const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
require("dotenv").config({ quiet: true });

function connection(key) {
  if (!process.env[key]) throw new Error(`Missing ${key}`);
  const url = new URL(process.env[key]);
  if (!/^postgres(ql)?:$/.test(url.protocol) || !url.hostname || !url.pathname.slice(1) ||
      (url.searchParams.get("schema") || "public") !== "public") {
    throw new Error(`Expected a public-schema PostgreSQL URL in ${key}`);
  }
  const target = key === "DATABASE_URL";
  if (target && (!/\.(supabase\.co|pooler\.supabase\.com)$/.test(url.hostname) ||
      (url.port && url.port !== "5432"))) {
    throw new Error("Set DATABASE_URL to a Supabase direct or session connection on port 5432");
  }
  return {
    PATH: process.env.PATH, HOME: process.env.HOME, PGCONNECT_TIMEOUT: "15",
    PGHOST: url.hostname, PGPORT: url.port || "5432",
    PGUSER: decodeURIComponent(url.username), PGPASSWORD: decodeURIComponent(url.password),
    PGDATABASE: decodeURIComponent(url.pathname.slice(1)),
    PGSSLMODE: target ? "require" : url.searchParams.get("sslmode") || "prefer",
  };
}

function run(env, tool, ...args) {
  return execFileSync(tool, args, { env, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
}
const query = (env, sql) => run(env, "psql", "-XAtw", "-v", "ON_ERROR_STOP=1", "-c", sql).trim();

// Use the deployed app's Cloud SQL login without writing production secrets to disk.
function useProductionLogin(source) {
  if (source.PGHOST !== "127.0.0.1" || source.PGPORT !== "55432")
    throw new Error("Expected the Cloud SQL proxy on 127.0.0.1:55432");
  const raw = execFileSync("gcloud", [
    "secrets", "versions", "access", "latest", "--secret=botwebai-env-prod",
    "--project=halogen-episode-504208-e3"
  ], { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
  try {
    const url = new URL(JSON.parse(raw).DATABASE_URL);
    if (!["postgres:", "postgresql:"].includes(url.protocol) ||
        !["localhost", "127.0.0.1"].includes(url.hostname) ||
        !url.username || !url.password || !url.pathname.slice(1) ||
        (url.searchParams.get("schema") || "public") !== "public") throw new Error();
    source.PGUSER = decodeURIComponent(url.username);
    source.PGPASSWORD = decodeURIComponent(url.password);
    source.PGDATABASE = decodeURIComponent(url.pathname.slice(1));
  } catch {
    throw new Error("Production secret does not contain a usable Cloud SQL proxy DATABASE_URL. Check the pre-cutover secret version.");
  }
}

function transfer() {
  const flags = process.argv.slice(2);
  if (flags.some(flag => !["--cloud-secret", "--check", "--archive-empty"].includes(flag)))
    throw new Error("Supported options are --check, --cloud-secret and --archive-empty");
  const source = connection("CLOUD_SQL_DATABASE_URL");
  const target = connection("DATABASE_URL");
  if (flags.includes("--cloud-secret")) useProductionLogin(source);
  if (source.PGHOST === target.PGHOST) throw new Error("Check source and destination hosts");
  for (const [label, env] of [["Cloud SQL", source], ["Supabase", target]]) {
    try {
      query(env, "SELECT 1");
    } catch {
      const hint = env === source ? " For password errors, check the source login or use --cloud-secret. For connection errors, check the proxy terminal." : "";
      throw new Error(`${label} connection failed at ${env.PGHOST}:${env.PGPORT}.${hint}`);
    }
    console.log(`${label} connection OK`);
  }
  if (process.argv.includes("--check")) return;
  const inventory = env => JSON.parse(query(env, `SELECT coalesce(json_object_agg(name, cols), '{}')
    FROM (SELECT format('public.%I', c.relname) AS name,
      jsonb_object_agg(a.attname, jsonb_build_array(t.typname, a.atttypmod, a.attnotnull)) AS cols
      FROM pg_class c JOIN pg_attribute a ON a.attrelid=c.oid
      JOIN pg_type t ON t.oid=a.atttypid
      WHERE c.relnamespace='public'::regnamespace AND c.relkind IN ('r','p')
        AND a.attnum>0 AND NOT a.attisdropped
      GROUP BY c.relname) AS tables`));
  const dest = inventory(target);
  const original = inventory(source);
  const tables = Object.keys(original);
  if (!tables.includes('public."KnowledgeChunk"')) throw new Error("Check the BotWebAI source database");
  const existing = tables.filter(table => dest[table]);
  const missing = tables.filter(table => !dest[table]);
  const archiveEmpty = existing.length > 0 && flags.includes("--archive-empty");
  const dataOnly = existing.length > 0 && !archiveEmpty;
  let prepare = "";
  if (existing.length) {
    const populated = query(target, existing.map(table =>
      `SELECT '${table.replaceAll("'", "''")}' WHERE EXISTS (SELECT FROM ${table})`).join(" UNION ALL "));
    if (populated) throw new Error("Destination already contains rows. No changes made. Tables:\n" + populated);
    if (archiveEmpty) {
      const enumNames = env => query(env, `SELECT format('public.%I', typname) FROM pg_type
        WHERE typnamespace='public'::regnamespace AND typtype='e'`).split("\n").filter(Boolean);
      const sourceEnums = new Set(enumNames(source));
      const enums = enumNames(target).filter(name => sourceEnums.has(name));
      const schema = fs.readFileSync(path.join(__dirname, "../prisma/schema.prisma"), "utf8");
      prepare = require("./empty-schema.cjs").archiveEmpty(existing, enums, schema);
      console.log("Archiving empty tables in botwebai_empty_backup:", existing.join(", "));
    } else {
      const differences = missing.filter(t => t !== "public._prisma_migrations").map(t => "Missing table " + t);
      for (const t of existing) {
        for (const col of new Set([...Object.keys(original[t]), ...Object.keys(dest[t])])) {
          const src = original[t][col], dst = dest[t][col];
          if (JSON.stringify(src) !== JSON.stringify(dst))
            differences.push(`${t}.${col}: ${!src ? "only in Supabase" : !dst ? "missing in Supabase" : "type or nullability differs"}`);
        }
      }
      if (differences.length) throw new Error(differences.join("\n") +
        "\nTo preserve empty definitions and restore the source schema, add --archive-empty.");
    }
  }
  console.log(dataOnly ? "Loading matching empty tables" : "Creating app tables");
  const counts = tables.map(table => query(source, 'SELECT count(*) FROM ' + table));
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "botwebai-"));
  const archive = path.join(dir, "source.dump");
  const list = path.join(dir, "restore.list");
  const sql = path.join(dir, "restore.sql");
  try {
    const history = path.join(dir, "history.sql");
    const createHistory = dataOnly && missing.includes("public._prisma_migrations");
    if (createHistory) run(source, "pg_dump", "-w", "--schema-only", "--no-owner",
      "--no-acl", "-t", "public._prisma_migrations", "-f", history);
    run(source, "pg_dump", "-w", "-Fc", ...(dataOnly ? ["--data-only"] : []), "--schema=public", "-f", archive);
    // Supabase already owns public. Preserve its schema and omit source roles and grants.
    const toc = run(source, "pg_restore", "-l", archive);
    fs.writeFileSync(list, toc.split("\n").filter(line =>
      !/ (SCHEMA - public |COMMENT - SCHEMA public )/.test(line)).join("\n"));
    run(source, "pg_restore", "--no-owner", "--no-acl", "-L", list, "-f", sql, archive);
    if (dataOnly && / SEQUENCE SET /.test(toc))
      throw new Error("Use a fresh target for sequence-backed tables");
    const checks = tables.map((table, i) =>
      `IF (SELECT count(*) FROM ${table}) <> ${counts[i]} THEN RAISE EXCEPTION 'Row count mismatch at table ${i+1}'; END IF;`);
    run(target, "psql", "-Xqw", "-v", "ON_ERROR_STOP=1", "--single-transaction",
      ...(prepare ? ["-c", prepare] : []),
      "-c", "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public",
      ...(createHistory ? ["-f", history] : []),
      ...(dataOnly ? ["-c", `LOCK TABLE ${tables.join(", ")} IN SHARE ROW EXCLUSIVE MODE NOWAIT`,
        "-c", "DO $$ BEGIN " + tables.map(table =>
          `IF EXISTS (SELECT FROM ${table}) THEN RAISE EXCEPTION 'Destination changed'; END IF;`
        ).join("\n") + " END $$"] : []),
      "-f", sql,
      "-c", `REVOKE ALL ON TABLE ${tables.join(", ")} FROM anon, authenticated, PUBLIC`,
      "-c", "DO $$ BEGIN " + checks.join("\n") + " END $$");
    console.log(`Imported and verified row counts for ${tables.length} public tables.`);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
try { transfer(); } catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
