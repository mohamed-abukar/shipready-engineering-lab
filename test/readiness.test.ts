import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import pg from "pg";
import { Writable } from "node:stream";
import { buildApp } from "../src/app.js";
import { config } from "../src/config.js";
import { hashPassword, verifyPassword } from "../src/password.js";
import { seed } from "../scripts/seed.js";
const testUrl = new URL(
  process.env.TEST_DATABASE_URL ||
    "postgres://shipready@127.0.0.1:55439/shipready_test",
);
if (
  testUrl.hostname !== "127.0.0.1" ||
  testUrl.port !== "55439" ||
  testUrl.pathname !== "/shipready_test"
)
  throw new Error(
    "Tests require the isolated local shipready_test database on port 55439",
  );
const pool = new pg.Pool({ connectionString: testUrl.toString(), max: 10 });
let logs = "";
const stream = new Writable({
  write(chunk, _enc, done) {
    logs += chunk.toString();
    done();
  },
});
const app = await buildApp(
  pool,
  "test-only-secret-with-at-least-32-characters",
  stream,
);
let admin: string, viewer: string, other: string;
const body = {
  items: [{ sku: "SYNTHETIC-01", quantity: 2, unitPriceCents: 450 }],
};
const headers = (token: string, key = "key-" + crypto.randomUUID()) => ({
  authorization: "Bearer " + token,
  "idempotency-key": key,
});
const create = (token = admin, key?: string, payload: any = body) =>
  app.inject({
    method: "POST",
    url: "/orders",
    headers: headers(token, key),
    payload,
  });
before(async () => {
  await pool.query("TRUNCATE tenants CASCADE");
  await seed(pool);
  const login = async (username: string) =>
    (
      await app.inject({
        method: "POST",
        url: "/auth/login",
        payload: { username, password: "fictional-demo-only" },
      })
    ).json().token;
  admin = await login("juniper-admin");
  viewer = await login("juniper-viewer");
  other = await login("cedar-admin");
});
after(async () => {
  await app.close();
  await pool.end();
});
test("password hashes verify and reject wrong passwords", () => {
  const hash = hashPassword("synthetic");
  assert.equal(verifyPassword("synthetic", hash), true);
  assert.equal(verifyPassword("incorrect", hash), false);
});
test("F01 tenant isolation and role enforcement", async () => {
  const made = await create();
  assert.equal(made.statusCode, 201);
  const id = made.json().id;
  assert.equal(
    (await app.inject({ url: "/orders/" + id, headers: headers(other) }))
      .statusCode,
    404,
  );
  assert.equal((await create(viewer)).statusCode, 403);
  const own = await app.inject({
    url: "/orders/" + id,
    headers: headers(viewer),
  });
  assert.equal(own.statusCode, 200);
  assert.equal(own.json().items.length, 1);
  const list = await app.inject({ url: "/orders", headers: headers(other) });
  assert.equal(
    list.json().some((o: any) => o.id === id),
    false,
  );
});
test("F02 database rejects negative quantities and prices", async () => {
  const made = await create();
  for (const [quantity, price] of [
    [-1, 1],
    [1, -1],
  ])
    await assert.rejects(
      pool.query(
        "INSERT INTO order_items(order_id,sku,quantity,unit_price_cents) VALUES ($1,$2,$3,$4)",
        [made.json().id, "INVALID", quantity, price],
      ),
      { code: "23514" },
    );
});
test("F03 concurrent retries replay one order; changed body conflicts; keys scoped by tenant and user", async () => {
  const key = crypto.randomUUID();
  const responses = await Promise.all(
    Array.from({ length: 6 }, () => create(admin, key)),
  );
  assert.ok(responses.every((r) => r.statusCode === 201));
  assert.equal(new Set(responses.map((r) => r.json().id)).size, 1);
  assert.equal(
    (
      await create(admin, key, {
        items: [{ sku: "CHANGED", quantity: 1, unitPriceCents: 1 }],
      })
    ).statusCode,
    409,
  );
  const second = await create(other, key);
  assert.equal(second.statusCode, 201);
  assert.notEqual(second.json().id, responses[0].json().id);
});
test("F04 rejects invalid quantities, unknown fields, malformed IDs and missing idempotency keys", async () => {
  assert.equal(
    (
      await create(admin, undefined, {
        items: [{ sku: "BAD", quantity: 0, unitPriceCents: 1 }],
      })
    ).statusCode,
    400,
  );
  assert.equal(
    (await create(admin, undefined, { ...body, tenant: "forged" })).statusCode,
    400,
  );
  assert.equal(
    (await app.inject({ url: "/orders/not-a-uuid", headers: headers(admin) }))
      .statusCode,
    400,
  );
  assert.equal(
    (
      await app.inject({
        method: "POST",
        url: "/orders",
        headers: { authorization: "Bearer " + admin },
        payload: body,
      })
    ).statusCode,
    400,
  );
});
test("F05 config fails closed", () => {
  assert.throws(() => config({}));
  assert.throws(() =>
    config({ DATABASE_URL: "postgres://local/db", JWT_SECRET: "short" }),
  );
  assert.throws(() =>
    config({
      DATABASE_URL: "postgres://local/db",
      JWT_SECRET: "x".repeat(40),
      PORT: "invalid",
    }),
  );
});
test("F06 authentication logs contain no passwords or tokens", async () => {
  await app.inject({
    method: "POST",
    url: "/auth/login",
    payload: { username: "juniper-admin", password: "unique-sensitive-marker" },
  });
  assert.equal(logs.includes("unique-sensitive-marker"), false);
  assert.equal(logs.includes(admin), false);
});
test("F07 readiness fails when database unavailable; liveness stays healthy", async () => {
  const offline = new pg.Pool({
    connectionString: "postgres://shipready@127.0.0.1:1/shipready",
    connectionTimeoutMillis: 200,
  });
  const isolated = await buildApp(
    offline,
    "test-only-secret-with-at-least-32-characters",
    stream,
  );
  try {
    assert.equal((await isolated.inject("/health")).statusCode, 200);
    assert.equal((await isolated.inject("/ready")).statusCode, 503);
  } finally {
    await isolated.close();
    await offline.end();
  }
});
test("transaction rollback removes order and idempotency record when item insert fails", async () => {
  await pool.query(
    "CREATE FUNCTION test_fail_item() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.sku='FAIL-INSERT' THEN RAISE EXCEPTION 'synthetic failure'; END IF; RETURN NEW; END $$",
  );
  await pool.query(
    "CREATE TRIGGER test_fail BEFORE INSERT ON order_items FOR EACH ROW EXECUTE FUNCTION test_fail_item()",
  );
  const count = async () =>
    Number((await pool.query("SELECT count(*) FROM orders")).rows[0].count);
  const before = await count();
  const key = crypto.randomUUID();
  try {
    assert.equal(
      (
        await create(admin, key, {
          items: [{ sku: "FAIL-INSERT", quantity: 1, unitPriceCents: 1 }],
        })
      ).statusCode,
      500,
    );
    assert.equal(await count(), before);
    assert.equal(
      (
        await pool.query(
          "SELECT count(*) FROM idempotency_records WHERE key=$1",
          [key],
        )
      ).rows[0].count,
      "0",
    );
  } finally {
    await pool.query("DROP TRIGGER test_fail ON order_items");
    await pool.query("DROP FUNCTION test_fail_item()");
  }
  assert.equal((await create(admin, key)).statusCode, 201);
});
test("authentication rejects missing, invalid and expired tokens", async () => {
  for (const token of [
    "",
    "invalid",
    app.jwt.sign(
      { sub: "fake", tenant: "fake", role: "admin" },
      { expiresIn: -1 },
    ),
  ])
    assert.equal(
      (
        await app.inject({
          url: "/orders",
          headers: { authorization: "Bearer " + token },
        })
      ).statusCode,
      401,
    );
  assert.equal(
    (
      await app.inject({
        method: "POST",
        url: "/auth/login",
        payload: { username: "unknown", password: "no" },
      })
    ).statusCode,
    401,
  );
});
test("healthy readiness and OpenAPI describe order routes", async () => {
  assert.equal((await app.inject("/ready")).statusCode, 200);
  assert.ok(app.swagger().paths?.["/orders"]);
});

test("viewer cannot create orders", async () => {
  assert.equal((await create(viewer)).statusCode, 403);
});

test("database prevents cross-tenant creator references", async () => {
  await assert.rejects(
    pool.query(
      "INSERT INTO orders(id,tenant_id,created_by) VALUES ($1,$2,$3)",
      [
        crypto.randomUUID(),
        "10000000-0000-4000-8000-000000000001",
        "20000000-0000-4000-8000-000000000003",
      ],
    ),
    { code: "23503" },
  );
});
test("idempotency replay survives app recreation and equivalent property ordering", async () => {
  const key = crypto.randomUUID();
  const first = await create(admin, key);
  const secondApp = await buildApp(
    pool,
    "test-only-secret-with-at-least-32-characters",
    stream,
  );
  try {
    const second = await secondApp.inject({
      method: "POST",
      url: "/orders",
      headers: headers(admin, key),
      payload: {
        items: [{ unitPriceCents: 450, quantity: 2, sku: "SYNTHETIC-01" }],
      },
    });
    assert.equal(second.statusCode, 201);
    assert.equal(second.json().id, first.json().id);
    const result = await pool.query("SELECT count(*) FROM orders WHERE id=$1", [
      first.json().id,
    ]);
    assert.equal(result.rows[0].count, "1");
  } finally {
    await secondApp.close();
  }
});
test("body bounds and strict types reject oversized and malformed inputs", async () => {
  for (const payload of [
    { items: [] },
    { items: Array(51).fill(body.items[0]) },
    { items: [{ sku: "BAD", quantity: "2", unitPriceCents: 1 }] },
    { items: [{ sku: "BAD", quantity: 1, unitPriceCents: -1 }] },
  ])
    assert.equal((await create(admin, undefined, payload)).statusCode, 400);
  const large = await app.inject({
    method: "POST",
    url: "/orders",
    headers: headers(admin),
    payload: {
      items: [{ sku: "x".repeat(40000), quantity: 1, unitPriceCents: 1 }],
    },
  });
  assert.equal(large.statusCode, 413);
});
