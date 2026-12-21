// Only move empty Prisma tables. Keep their indexes, constraints and enum types
// together in a private schema so the original definitions remain available.
function archiveEmpty(tables, enums, schema) {
  const models = new Set([...schema.matchAll(/^model (\w+) /gm)].map(m => 'public."' + m[1] + '"'));
  models.add("public._prisma_migrations");
  const types = new Set([...schema.matchAll(/^enum (\w+) /gm)].map(m => 'public."' + m[1] + '"'));
  if (!tables.length || tables.some(t => !models.has(t)) || enums.some(t => !types.has(t)))
    throw new Error("Cannot archive objects outside the Prisma schema");
  const backup = "botwebai_empty_backup";
  return [
    "SET LOCAL lock_timeout = '5s'",
    `LOCK TABLE ${tables.join(", ")} IN ACCESS EXCLUSIVE MODE NOWAIT`,
    `DO $$ BEGIN
      ${tables.map(t => `IF EXISTS (SELECT FROM ${t}) THEN RAISE EXCEPTION 'Destination changed: ${t}'; END IF;`).join("\n")}
      IF EXISTS (
        WITH app AS (SELECT unnest(ARRAY[${tables.map(t => `'${t}'::regclass`).join(",")}]) AS id)
        SELECT FROM pg_constraint WHERE confrelid IN (SELECT id FROM app)
          AND conrelid NOT IN (SELECT id FROM app)
        UNION ALL
        SELECT FROM pg_depend d JOIN pg_rewrite r ON r.oid=d.objid
          WHERE d.classid='pg_rewrite'::regclass AND d.refclassid='pg_class'::regclass
          AND d.refobjid IN (SELECT id FROM app) AND r.ev_class NOT IN (SELECT id FROM app)
        ${enums.length ? `UNION ALL SELECT FROM pg_attribute WHERE attrelid NOT IN (SELECT id FROM app)
          AND atttypid IN (${enums.map(t => `'${t}'::regtype`).join(",")}) AND NOT attisdropped` : ""}
      ) THEN RAISE EXCEPTION 'Other objects depend on the empty app schema'; END IF;
    END $$`,
    `CREATE SCHEMA ${backup}`,
    ...tables.map(t => `ALTER TABLE ${t} SET SCHEMA ${backup}`),
    ...enums.map(t => `ALTER TYPE ${t} SET SCHEMA ${backup}`),
  ].join(";\n") + ";";
}
module.exports = { archiveEmpty };
