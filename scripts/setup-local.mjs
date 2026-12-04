import { existsSync, writeFileSync } from "node:fs";
import { randomBytes } from "node:crypto";
if (existsSync(".env"))
  throw new Error(".env already exists; refusing to overwrite");
const password = randomBytes(24).toString("hex");
writeFileSync(
  ".env",
  `POSTGRES_PASSWORD=${password}\nDATABASE_URL=postgres://shipready:${password}@127.0.0.1:55439/shipready\nTEST_DATABASE_URL=postgres://shipready:${password}@127.0.0.1:55439/shipready_test\nJWT_SECRET=${randomBytes(32).toString("hex")}\nPORT=3109\n`,
  { mode: 0o600 },
);
console.log("Created local .env with random secrets; do not publish it.");
