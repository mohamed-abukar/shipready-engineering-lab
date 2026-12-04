import Fastify, { LogController, type FastifyError } from "fastify";
import jwt from "@fastify/jwt";
import swagger from "@fastify/swagger";
import { createHash, randomUUID } from "node:crypto";
import type pg from "pg";
import { verifyPassword } from "./password.js";
type Principal = { sub: string; tenant: string; role: string };
type OrderBody = {
  items: { sku: string; quantity: number; unitPriceCents: number }[];
};
export async function buildApp(
  pool: pg.Pool,
  secret: string,
  logStream?: NodeJS.WritableStream,
) {
  const app = Fastify({
    ajv: { customOptions: { removeAdditional: false, coerceTypes: false } },
    bodyLimit: 32768,
    logger: logStream ? { stream: logStream } : true,
    logController: new LogController({ disableRequestLogging: true }),
  });
  await app.register(jwt, { secret, sign: { expiresIn: "15m" } });
  await app.register(swagger, {
    openapi: {
      info: { title: "ShipReady fictional orders", version: "1.0.0" },
      components: {
        securitySchemes: {
          bearerAuth: { type: "http", scheme: "bearer", bearerFormat: "JWT" },
        },
      },
    },
  });
  app.setErrorHandler((cause, req, reply) => {
    const error = cause as FastifyError;
    req.log.error({ code: error.code }, "request failed");
    reply
      .code(error.validation ? 400 : error.statusCode || 500)
      .send({
        error: error.validation
          ? "Invalid request"
          : error.statusCode && error.statusCode < 500
            ? error.message
            : "Internal error",
      });
  });
  app.addHook("onResponse", async (req, reply) => {
    req.log.info(
      { route: req.routeOptions.url, status: reply.statusCode },
      "request completed",
    );
  });
  app.get("/health", async () => ({ status: "ok" }));
  app.get("/ready", async (_req, reply) => {
    try {
      await pool
        .query("SELECT 1 FROM schema_migrations WHERE name=$1", [
          "002_readiness.sql",
        ])
        .then((r) => {
          if (!r.rowCount) throw new Error("migration missing");
        });
      return { status: "ready" };
    } catch {
      return reply.code(503).send({ status: "unavailable" });
    }
  });
  app.post<{ Body: { username: string; password: string } }>(
    "/auth/login",
    {
      schema: {
        body: {
          type: "object",
          required: ["username", "password"],
          additionalProperties: false,
          properties: {
            username: { type: "string", minLength: 1, maxLength: 80 },
            password: { type: "string", minLength: 1, maxLength: 128 },
          },
        },
      },
    },
    async (req, reply) => {
      req.log.info({ event: "login_attempt" }, "authentication");
      const { rows } = await pool.query(
        "SELECT * FROM users WHERE username=$1",
        [req.body.username],
      );
      const user = rows[0];
      if (!user || !verifyPassword(req.body.password, user.password_hash))
        return reply.code(401).send({ error: "Invalid credentials" });
      return {
        token: app.jwt.sign({
          sub: user.id,
          tenant: user.tenant_id,
          role: user.role,
        }),
      };
    },
  );
  await app.register(async (api) => {
    api.addHook("onRequest", async (req, reply) => {
      try {
        await req.jwtVerify();
      } catch {
        return reply.code(401).send({ error: "Unauthorized" });
      }
    });
    api.get(
      "/orders",
      { schema: { security: [{ bearerAuth: [] }] } },
      async (req) => {
        const p = req.user as Principal;
        return (
          await pool.query(
            "SELECT * FROM orders WHERE tenant_id=$1 ORDER BY created_at DESC,id DESC LIMIT 50",
            [p.tenant],
          )
        ).rows;
      },
    );
    api.get<{ Params: { id: string } }>(
      "/orders/:id",
      {
        schema: {
          security: [{ bearerAuth: [] }],
          params: {
            type: "object",
            required: ["id"],
            properties: { id: { type: "string", format: "uuid" } },
          },
        },
      },
      async (req, reply) => {
        const p = req.user as Principal;
        const { rows } = await pool.query(
          "SELECT * FROM orders WHERE id=$1 AND tenant_id=$2",
          [req.params.id, p.tenant],
        );
        if (!rows[0]) return reply.code(404).send({ error: "Not found" });
        return {
          ...rows[0],
          items: (
            await pool.query(
              "SELECT sku,quantity,unit_price_cents FROM order_items WHERE order_id=$1",
              [req.params.id],
            )
          ).rows,
        };
      },
    );
    api.post<{ Body: OrderBody }>(
      "/orders",
      {
        schema: {
          security: [{ bearerAuth: [] }],
          headers: {
            type: "object",
            required: ["idempotency-key"],
            properties: {
              "idempotency-key": {
                type: "string",
                minLength: 1,
                maxLength: 100,
                pattern: "^[A-Za-z0-9_-]+$",
              },
            },
          },
          body: {
            type: "object",
            additionalProperties: false,
            required: ["items"],
            properties: {
              items: {
                type: "array",
                minItems: 1,
                maxItems: 50,
                items: {
                  type: "object",
                  additionalProperties: false,
                  required: ["sku", "quantity", "unitPriceCents"],
                  properties: {
                    sku: {
                      type: "string",
                      minLength: 1,
                      maxLength: 64,
                      pattern: "^[A-Za-z0-9_-]+$",
                    },
                    quantity: { type: "integer", minimum: 1, maximum: 10000 },
                    unitPriceCents: {
                      type: "integer",
                      minimum: 0,
                      maximum: 100000000,
                    },
                  },
                },
              },
            },
          },
        },
      },
      async (req, reply) => {
        const p = req.user as Principal;
        if (p.role !== "admin")
          return reply.code(403).send({ error: "Forbidden" });
        const key = req.headers["idempotency-key"] as string;
        const hash = createHash("sha256")
          .update(
            JSON.stringify(
              req.body.items.map((i) => [i.sku, i.quantity, i.unitPriceCents]),
            ),
          )
          .digest("hex");
        const client = await pool.connect();
        try {
          await client.query("BEGIN");
          // Serialize retries across processes; hash collisions only reduce concurrency.
          await client.query(
            "SELECT pg_advisory_xact_lock(hashtextextended($1,0))",
            [JSON.stringify([p.tenant, p.sub, key])],
          );
          const existing = (
            await client.query(
              "SELECT request_hash,order_id FROM idempotency_records WHERE tenant_id=$1 AND user_id=$2 AND key=$3",
              [p.tenant, p.sub, key],
            )
          ).rows[0];
          if (existing) {
            await client.query("COMMIT");
            return existing.request_hash === hash
              ? reply.code(201).send({ id: existing.order_id })
              : reply
                  .code(409)
                  .send({
                    error: "Idempotency key reused with different payload",
                  });
          }
          const id = randomUUID();
          await client.query(
            "INSERT INTO orders(id,tenant_id,created_by) VALUES ($1,$2,$3)",
            [id, p.tenant, p.sub],
          );
          for (const item of req.body.items)
            await client.query(
              "INSERT INTO order_items(order_id,sku,quantity,unit_price_cents) VALUES ($1,$2,$3,$4)",
              [id, item.sku, item.quantity, item.unitPriceCents],
            );
          await client.query(
            "INSERT INTO idempotency_records(tenant_id,user_id,key,request_hash,order_id) VALUES ($1,$2,$3,$4,$5)",
            [p.tenant, p.sub, key, hash, id],
          );
          await client.query("COMMIT");
          return reply.code(201).send({ id });
        } catch (error) {
          await client.query("ROLLBACK");
          throw error;
        } finally {
          client.release();
        }
      },
    );
  });
  await app.ready();
  return app;
}
