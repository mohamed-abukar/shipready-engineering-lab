export function config(env: NodeJS.ProcessEnv = process.env) {
  const databaseUrl = env.DATABASE_URL,
    secret = env.JWT_SECRET,
    port = Number(env.PORT || 3109);
  if (!databaseUrl || !/^postgres(ql)?:\/\//.test(databaseUrl))
    throw new Error("DATABASE_URL must be a PostgreSQL URL");
  if (!secret || secret.length < 32 || secret.includes("replace-with"))
    throw new Error(
      "JWT_SECRET requires at least 32 characters and no example placeholder",
    );
  if (!Number.isInteger(port) || port < 1024 || port > 65535)
    throw new Error("PORT must be an integer between 1024 and 65535");
  return { databaseUrl, secret, port };
}
