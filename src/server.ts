import pg from "pg";
import { config } from "./config.js";
import { buildApp } from "./app.js";
const c = config();
const pool = new pg.Pool({
  connectionString: c.databaseUrl,
  max: 10,
  connectionTimeoutMillis: 2000,
  statement_timeout: 5000,
});
const app = await buildApp(pool, c.secret);
for (const signal of ["SIGTERM", "SIGINT"])
  process.once(signal, () => {
    void app.close().then(() => pool.end());
  });
await app.listen({ host: "127.0.0.1", port: c.port });
