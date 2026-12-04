const url = new URL(process.env.TEST_DATABASE_URL!);
if (
  url.hostname !== "127.0.0.1" ||
  url.port !== "55439" ||
  url.pathname !== "/shipready_test"
)
  throw new Error("Refusing non-isolated test target");
process.env.DATABASE_URL = url.toString();
await import("./migrate.js");
export {};
