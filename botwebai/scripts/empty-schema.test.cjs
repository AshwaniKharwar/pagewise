const { test } = require("node:test");
const assert = require("node:assert/strict");
const { PGlite } = require("@electric-sql/pglite");
const { archiveEmpty } = require("./empty-schema.cjs");
const schema = require("node:fs").readFileSync(require("node:path").join(__dirname, "../prisma/schema.prisma"), "utf8");

test("archive empty app objects transactionally", async () => {
  const db = new PGlite();
  try {
    const sql = archiveEmpty(['public."Bot"', 'public."User"'], ['public."BotMode"'], schema);
    assert.throws(() => archiveEmpty(["public.other"], [], schema));
    await db.exec(`CREATE TYPE "BotMode" AS ENUM ('old');
      CREATE TABLE "User"(id int primary key);
      CREATE TABLE "Bot"(id int references "User", mode "BotMode");
      CREATE TABLE other(id int); INSERT INTO other VALUES (7);`);
    await assert.rejects(db.transaction(async tx => {
      await tx.exec('INSERT INTO "User" VALUES (1)');
      await tx.exec(sql);
    }), /Destination changed/);
    await assert.rejects(db.transaction(async tx => {
      await tx.exec('CREATE VIEW users_view AS SELECT * FROM "User"');
      await tx.exec(sql);
    }), /Other objects depend/);
    await assert.rejects(db.transaction(async tx => {
      await tx.exec(sql);
      throw new Error("restore failed");
    }), /restore failed/);
    await db.transaction(async tx => {
      await tx.exec(sql);
      await tx.exec(`CREATE TYPE "BotMode" AS ENUM ('new');
        CREATE TABLE "User"(id text primary key); INSERT INTO "User" VALUES ('abc');`);
    });
    assert.deepEqual((await db.query('SELECT * FROM "User"')).rows, [{id:"abc"}]);
    assert.deepEqual((await db.query('SELECT * FROM botwebai_empty_backup."User"')).rows, []);
    assert.deepEqual((await db.query("SELECT * FROM other")).rows, [{id:7}]);
  } finally { await db.close(); }
});
