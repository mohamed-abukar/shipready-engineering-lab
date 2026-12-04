import pg from "pg";
import { hashPassword } from "../src/password.js";
export const tenantA = "10000000-0000-4000-8000-000000000001",
  tenantB = "10000000-0000-4000-8000-000000000002";
export async function seed(pool: pg.Pool) {
  for (const [id, name] of [
    [tenantA, "Juniper Workshop"],
    [tenantB, "Cedar Supply"],
  ])
    await pool.query(
      "INSERT INTO tenants VALUES ($1,$2) ON CONFLICT DO NOTHING",
      [id, name],
    );
  for (const [id, t, u, r] of [
    ["20000000-0000-4000-8000-000000000001", tenantA, "juniper-admin", "admin"],
    [
      "20000000-0000-4000-8000-000000000002",
      tenantA,
      "juniper-viewer",
      "viewer",
    ],
    ["20000000-0000-4000-8000-000000000003", tenantB, "cedar-admin", "admin"],
  ])
    await pool.query(
      "INSERT INTO users VALUES ($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING",
      [id, t, u, hashPassword("fictional-demo-only"), r],
    );
}
if (process.argv[1]?.endsWith("seed.ts")) {
  const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
  try {
    await seed(pool);
  } finally {
    await pool.end();
  }
}
