const assert = require("node:assert/strict");
const { X509Certificate } = require("node:crypto");
const test = require("node:test");
const { Client } = require("pg");
const { postgresConnectionString } = require("../lib/postgres-connection.ts");

for (const host of ["aws-1-ap-northeast-2.pooler.supabase.com", "db.example.supabase.co"]) {
  test(`pg verifies ${host} with the Supabase CA`, () => {
    const connectionString = postgresConnectionString(
      `postgresql://postgres.example:p%40ss@${host}:5432/postgres?sslmode=require&schema=public`
    );
    const url = new URL(connectionString);
    assert.equal(url.searchParams.get("sslmode"), "verify-full");
    assert.equal(url.searchParams.get("schema"), "public");
    const client = new Client({ connectionString });
    assert.equal(client.password, "p@ss");
    assert.notEqual(client.ssl.rejectUnauthorized, false);
    assert.equal(client.ssl.checkServerIdentity, undefined);
    const ca = new X509Certificate(client.ssl.ca);
    assert.ok(ca.ca);
    assert.match(ca.subject, /CN=Supabase Root 2021 CA/);
  });
}

test("other databases retain their connection settings", () => {
  const url = "postgres://localhost:55432/botwebai?schema=public";
  assert.equal(postgresConnectionString(url), url);
});
