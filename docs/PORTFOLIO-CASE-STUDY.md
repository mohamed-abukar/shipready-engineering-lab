# Evidence-based backend readiness: fictional order API

**Independent, self-authored engineering demonstration. Not a customer engagement or independent certification.**

I built and assessed a compact multi-tenant TypeScript/Fastify order API backed by PostgreSQL. The challenge was to show a complete consulting workflow: understand a small backend, reproduce meaningful defects, explain consequences, implement practical corrections and produce reviewable evidence.

The private educational baseline exposed authorization gaps, invalid database values, duplicate orders under retries, weak request contracts, permissive startup configuration, password-bearing logs and misleading readiness. Source inspection and a controlled EXPLAIN experiment also demonstrated the need for an aligned tenant listing index. Eight findings were documented with evidence, severity rationale, potential business consequences and verification criteria.

Corrections added tenant-filtered reads and admin-only writes, strict JSON schemas, database checks and tenant/creator foreign keys, atomic order/item/retry persistence, PostgreSQL-backed idempotency, generated local secrets, allowlisted logs, database-aware readiness and bounded indexed queries.

The original 11-test baseline run passed 3 and failed 8 expected-policy checks. The final expanded suite passed all 15 tests against a separate synthetic PostgreSQL database. Tests cover tenant isolation, viewer restrictions, six concurrent retries, app-recreated replay, changed-payload conflicts, forced SQL failure rollback, invalid inputs, authentication, log hygiene and readiness outages. Type checking, linting, build, migrations, seed reruns and a running HTTP smoke test succeeded.

On one controlled local dataset with 20,000 extra synthetic orders, the indexed listing used 6 buffer hits versus 207 in an equivalent missing-index condition. These are single query-plan observations, not a production throughput or commercial performance claim.

Deliverables include corrected code, regression tests, migration SQL, OpenAPI, architecture documentation, sanitized evidence and an eight-page audit report. A separate publication candidate excludes the intentionally deficient source and its Git history.

Relevant skills: backend assessment, TypeScript, Node.js, Fastify, PostgreSQL, transactional consistency, tenant authorization, idempotency, SQL constraints/indexes, integration testing, structured logging, OpenAPI and technical reporting.

This demonstrates a reproducible engineering method. No real customer, testimonial, financial saving or production security outcome is claimed. Production controls and operational validation remain outside this compact portfolio scope.
