import assert from "node:assert/strict";
const base = "http://127.0.0.1:3109";
for (const path of ["/health", "/ready"]) {
  const r = await fetch(base + path);
  assert.equal(r.status, 200);
  console.log(`GET ${path}: ${r.status} ${JSON.stringify(await r.json())}`);
}
const login = await fetch(base + "/auth/login", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({
    username: "juniper-admin",
    password: "fictional-demo-only",
  }),
});
assert.equal(login.status, 200);
const { token } = await login.json();
console.log("POST /auth/login: 200 (token omitted)");
const headers = {
  "content-type": "application/json",
  authorization: "Bearer " + token,
  "idempotency-key": "smoke-" + crypto.randomUUID(),
};
const options = {
  method: "POST",
  headers,
  body: JSON.stringify({
    items: [{ sku: "SYNTHETIC-SMOKE", quantity: 1, unitPriceCents: 100 }],
  }),
};
const first = await fetch(base + "/orders", options);
assert.equal(first.status, 201);
const order = await first.json();
const retry = await fetch(base + "/orders", options);
assert.equal(retry.status, 201);
assert.equal((await retry.json()).id, order.id);
console.log("POST /orders + retry: 201, same order ID (omitted)");
const detail = await fetch(base + "/orders/" + order.id, { headers });
assert.equal(detail.status, 200);
assert.equal((await detail.json()).items.length, 1);
console.log("GET /orders/:id: 200, one item");
