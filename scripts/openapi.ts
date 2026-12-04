import { writeFile } from "node:fs/promises";
import pg from "pg";
import { buildApp } from "../src/app.js";
import { config } from "../src/config.js";
const c = config(),
  pool = new pg.Pool({ connectionString: c.databaseUrl });
const app = await buildApp(pool, c.secret);
await writeFile(
  "docs/openapi.json",
  JSON.stringify(app.swagger(), null, 2) + "\n",
);
await app.close();
await pool.end();
