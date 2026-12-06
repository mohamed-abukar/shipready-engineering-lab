# ShipReady Engineering Lab

An independent backend production-readiness demonstration: assess a fictional multi-tenant order API, correct observed defects, and verify the corrections against PostgreSQL. This is self-authored portfolio work, not a customer engagement, security certification, or commercial production service. All business names and records are synthetic.

## Architecture and decisions

A single TypeScript/Fastify process uses PostgreSQL through parameterized SQL. Fastify supplies validation, structured Pino logging and JWT integration; PostgreSQL supplies transactions, constraints and cross-process retry serialization. SQL migrations keep the data model explicit. Node's built-in test runner avoids a separate test framework. Docker Compose isolates the disposable local database. No frontend or external services.

Node 24 LTS is the supported major ([release schedule](https://github.com/nodejs/Release)); validation uses application-owned JSON Schemas ([Fastify reference](https://fastify.dev/docs/latest/Reference/Validation-and-Serialization/)). Tested patch versions appear in `evidence/dependencies.txt`. Use a current patched Node 24 release before public release; the installed runtime used here was 24.13.0.

## Run locally

Requires Node 24, npm and Docker with Compose. Ports 3109 and 55439 must be free. From the repository root:

```sh
npm ci
node scripts/setup-local.mjs
# Skip setup-local if .env already exists; it refuses to overwrite it.
docker compose up -d --wait
npm run db:migrate
npm run db:seed
npm run dev
```

The API binds to `127.0.0.1:3109`; the database binds to `127.0.0.1:55439`. Setup generates random local secrets in ignored `.env`. Compose uses memory-backed PostgreSQL storage: **stopping/removing the database container loses synthetic data**. Re-run migrations and seed after recreation. No actual customer data belongs here.

## API examples

Synthetic users: `juniper-admin`, `juniper-viewer`, `cedar-admin`. Each uses the deliberately public fixture password `fictional-demo-only`. Never reuse these identities or password in production.

```sh
curl -s http://127.0.0.1:3109/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"juniper-admin","password":"fictional-demo-only"}'
# Copy returned token into TOKEN in your current shell.
curl -s http://127.0.0.1:3109/orders \
  -H "Authorization: Bearer $TOKEN" -H 'Idempotency-Key: example-001' \
  -H 'Content-Type: application/json' \
  -d '{"items":[{"sku":"DEMO-01","quantity":2,"unitPriceCents":450}]}'
curl -s http://127.0.0.1:3109/orders -H "Authorization: Bearer $TOKEN"
curl -s http://127.0.0.1:3109/orders/ORDER_UUID -H "Authorization: Bearer $TOKEN"
curl -s http://127.0.0.1:3109/health
curl -s http://127.0.0.1:3109/ready
```

Admins create; admins and viewers read within their own tenant. Detail requests for another tenant return 404. Lists return the newest 50 orders. Same user, tenant, key and equivalent item data replay the original 201 order ID; changed item data returns 409. Array order is significant. Keys never expire in this compact demo.

OpenAPI: `docs/openapi.json`. Regenerate with `npm run openapi`. Monetary amounts are integer cents; no payments occur.

## Verify

Tests destroy only synthetic rows in the separate `shipready_test` database. A guard requires the exact local host, port and database name. Create it once per container lifecycle:

```sh
docker compose exec -T db psql -U shipready -d shipready -c 'CREATE DATABASE shipready_test;'
npm run db:migrate:test
npm run typecheck
npm run lint
npm test
npm run build
# With npm run dev running in a separate terminal:
node scripts/smoke.mjs
# Optional measured query-plan experiment; changes roll back:
docker compose exec -T db psql -U shipready -d shipready_test < scripts/query-plan.sql
```

The recorded final test suite has 15 passing tests. The original 11-test baseline run had 3 passes and 8 expected failures. Evidence includes cross-tenant access, negative data, concurrent retries, rollback, strict validation, configuration failure, log hygiene and readiness outage coverage. Migration and seed reruns also succeeded. See `docs/VERIFICATION-REPORT.md` for exact commands and limitations.

## Reports and repository layout

- `src/`: API, configuration, password hashing and server lifecycle.
- `migrations/`: initial SQL and corrective migration.
- `scripts/`: setup, migration, seed, OpenAPI, smoke test, query-plan experiment and report generation.
- `test/`: PostgreSQL-backed regression tests plus configuration/password checks.
- `docs/`: architecture, audit, verification, portfolio case study and OpenAPI.
- `evidence/`: sanitized observed results.
- `output/pdf/`: professional audit report.

Verified improvements cover authorization, integrity and atomicity, idempotency, validation, configuration, logging, readiness and indexes. Findings are educational, observed against a self-authored baseline. See the audit for severity rationale and hypothetical business impact.

## Limits and publication

Local demonstration only: no TLS termination, login throttling, password reset, token revocation, row-level security, backup/restore validation, durable database volume, load testing, dependency-upgrade guarantee or production deployment. Password hashing is synchronous and unsuitable for unbounded authentication load. Roles and tenant membership are embedded in 15-minute tokens; changes take effect at token expiry. The local database user has elevated privileges; a real deployment requires restricted application and migration roles. Application-layer tenant checks require continued regression testing.

This public repository is derived only from the approved clean publication tree. The original private development history and deliberately deficient baseline are excluded. Publication was authorized under the owner's personal GitHub account; no application deployment is authorized or included. See `docs/PUBLICATION.md` for release provenance.

## License and attribution

The standard MIT text in `LICENSE` and the applicability notice in `LICENSE-SCOPE.md` must be read together. GitHub's repository-level license label describes the source-code license; it does not license the excluded documentation or audit PDF.

Original demonstration source code is licensed under the [MIT License](LICENSE), Copyright (c) 2026 Mohamed Abukar Mohamed Ibrahim. The grant is limited by [LICENSE-SCOPE.md](LICENSE-SCOPE.md): documentation, recorded assessment evidence and the audit PDF are excluded from the source-code grant, and any separate documentation terms remain unchanged. [Third-party notices](THIRD_PARTY_NOTICES.md) preserve dependency attribution and licenses.

The audit and portfolio documentation remain attributed to Mohamed Abukar Mohamed Ibrahim, Senior Software Engineer & Technical Lead, MSc Artificial Intelligence. The accepted audit PDF is preserved unchanged.
