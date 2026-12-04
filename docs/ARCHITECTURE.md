# Architecture

This independently authored fictional API uses a modular monolith: Fastify owns HTTP routing and authentication; PostgreSQL owns persistence, integrity and retry coordination. Direct SQL is appropriate for five small domain tables and makes audit evidence easy to inspect. The migrations ledger is infrastructure metadata.

```mermaid
flowchart LR
  C[Local API caller] -->|Loopback HTTP| A[Fastify: schemas and JWT]
  A --> Z[Tenant and role authorization]
  Z --> T[Parameterized SQL and transaction]
  T --> D[(Isolated PostgreSQL 17)]
  A --> L[Structured allowlisted logs]
```

## Request lifecycle and authorization

`/auth/login` validates credentials against salted scrypt hashes and signs a 15-minute JWT. Every order route verifies JWT before its handler. The server derives tenant, user and role from the signed token; no request tenant is trusted. Admins can create; viewers and admins can list/read their tenant's orders. Cross-tenant detail and unknown UUIDs both return 404. Schema failures are 400, missing/invalid tokens 401, forbidden roles 403, mismatched idempotent retries 409. Internal error details are suppressed.

Order creation is bounded to 50 items, quantities 1-10,000, unit prices 0-100,000,000 cents and 64-character SKUs. JSON bodies are limited to 32 KiB. Unknown body fields and numeric strings are rejected. Lists are capped at 50; pagination is intentionally deferred.

## Relationships

```mermaid
erDiagram
  tenants ||--o{ users : contains
  tenants ||--o{ orders : owns
  users ||--o{ orders : creates
  orders ||--|{ order_items : contains
  users ||--o{ idempotency_records : submits
  orders ||--o{ idempotency_records : references
```

The `(tenant_id,created_by)` foreign key prevents a user from creating an order under a different tenant, including direct SQL writes. Items refer to one order and inherit its access boundary through that parent. CHECK constraints protect quantity, price and SKU length even when the HTTP API is bypassed. The idempotency primary key is `(tenant_id,user_id,key)`. The application transaction ensures its referenced order belongs to the same principal; no database-wide RLS is claimed.

## Atomicity and retries

On one checked-out connection: BEGIN, acquire a transaction advisory lock keyed by tenant/user/key, inspect prior result, insert order and items, insert idempotency record, COMMIT. Failures roll back all writes; the connection is released. Concurrent retries wait and replay the committed ID. The unique key provides an additional integrity boundary. The hash uses explicit ordered item tuples, ignoring JSON property order. Array order remains meaningful. A reused key with a changed payload returns 409. Hash-lock collisions reduce concurrency without changing correctness. Pool connection and statement timeouts bound runtime operations. No external calls occur in a transaction.

Migration execution uses a separate transaction advisory lock and ledger; each pending SQL file and its ledger write commit atomically. Migration 002 deliberately fails on invalid legacy rows rather than silently discarding them. The educational baseline database was reset before remediation. A customer migration would require data repair and an operational migration plan.

## Logs and lifecycle

Pino JSON logs contain request ID, static route, status and allowlisted event/error code. Request/response auto-logging is disabled. Bodies, authorization headers, passwords, tokens, raw URLs, usernames and database connection strings are excluded by design. Logs still include local process metadata; captured publication evidence removes local paths. SIGINT/SIGTERM closes HTTP and then the pool.

`/health` is process liveness. `/ready` checks database connectivity and the corrective migration ledger entry; unavailable/missing-schema cases return 503 without connection details. This is a basic readiness signal, not full dependency health or schema drift detection.

## Deployment topology

Host Node process binds 127.0.0.1:3109. Dedicated Compose PostgreSQL binds 127.0.0.1:55439 with a project network and memory-backed data. The application database and destructive test database are separate. Tests require an explicitly guarded local target. Random secrets are generated inside ignored `.env`. No production topology is deployed. A production design would add TLS, durable storage, least-privilege roles, secret rotation, login abuse controls, monitoring and backup/restore drills.
