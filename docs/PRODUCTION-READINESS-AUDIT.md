# Production-readiness audit

**Independent engineering demonstration | Fictional application | 4 December 2026**

Mohamed Abukar Mohamed Ibrahim

Senior Software Engineer & Technical Lead

MSc Artificial Intelligence

Self-authored assessment, not an actual customer engagement or independent security certification.

## Executive summary

Eight verified or evidence-backed engineering findings were corrected in a self-authored fictional order API. The final suite passed 15 tests, while the original 11-test baseline run passed 3 and failed 8 expected-policy checks. Type checking, linting, build, migrations, seed, running HTTP smoke checks and dependency audit completed successfully. The result demonstrates a focused audit/remediation workflow; it is not production certification.

### Observed results

| Measure | Recorded result |
|---|---|
| Documented and remediated | 8 findings |
| Contextual severity distribution | 3 High / 4 Medium / 1 Low |
| Original baseline tests passed | 3 / 11 |
| Corrected implementation tests passed | 15 / 15 |
| Concurrent retries after remediation | 6 requests / 1 order |
| PostgreSQL shared-buffer hits | 207 to 6 |

The original suite contained 11 tests; the corrected suite contained 15, including four additional coverage blocks. These are separate suite results.

Buffer counts come from one warm local execution per condition with 20,000 extra synthetic rows; indexed query ran first. This is not a production throughput benchmark or performance guarantee.

## Assessment scope

One independently created TypeScript/Fastify API, PostgreSQL schema, local Compose configuration, regression tests and documentation. Synthetic tenants and users only. No customer engagement, employer code, external financial integration, remote deployment or publication. Scope excludes penetration testing, load certification and operational resilience validation.

## Methodology

Create a deliberately limited private baseline; inspect its source and schema; run focused expected-policy tests; capture failures; retain local-baseline Git tag; correct the implementation; rerun checks against isolated PostgreSQL. A separate source-retained baseline probe confirms viewer creation. For indexing, compare current and missing-index conditions on identical synthetic data inside a rolled-back transaction. Distinguish actual observations from hypothetical business consequences.

## Application architecture

A loopback HTTP caller reaches Fastify schemas, JWT authentication and tenant/role checks. Parameterized SQL uses a PostgreSQL pool. A single connection transaction persists order, items and retry record. PostgreSQL constraints enforce item values and tenant/creator references. JSON logs contain allowlisted operational fields. The disposable local database and destructive test database are separate.

## Findings summary

| ID | Finding | Severity | Status |
|---|---|---|---|
| F01 | Tenant and role authorization gaps | High | Corrected; focused evidence recorded |
| F02 | Missing value constraints and atomic order persistence | High | Corrected; focused evidence recorded |
| F03 | Retries create duplicate orders | Medium | Corrected; focused evidence recorded |
| F04 | Unvalidated order input | Medium | Corrected; focused evidence recorded |
| F05 | Configuration silently accepts missing secrets | Medium | Corrected; focused evidence recorded |
| F06 | Authentication passwords enter application logs | High | Corrected; focused evidence recorded |
| F07 | Readiness reports success without a database | Medium | Corrected; focused evidence recorded |
| F08 | Tenant listing lacks an aligned index | Low | Corrected; focused evidence recorded |

Severity distribution: 3 High, 4 Medium, 1 Low. Severity is contextual engineering judgment; no CVSS or certification is claimed.

## Detailed findings

### F01 - Tenant and role authorization gaps

**Severity:** High

**Severity rationale:** Cross-tenant confidentiality and explicit role boundaries were both bypassed with ordinary authenticated requests.

**Affected component:** Order route authorization

**Source or object:** src/app.ts: order detail and creation handlers

**Observed behavior:** A Cedar token retrieved a Juniper order with HTTP 200 instead of 404. A separate baseline viewer probe created an order with HTTP 201 instead of 403.

**Evidence:** evidence/baseline-tests.txt (F01); evidence/baseline-role-probe.txt.

**Technical impact:** The detail lookup used only the order UUID. Creation accepted any authenticated role.

**Potential business impact:** In a real hosted service, another tenant could disclose order details if an identifier became known, and read-only staff could submit orders. These are hypothetical impacts; no real records were involved.

**Recommended and implemented remediation:** Filter detail reads by signed tenant identity; require admin role for creation. Keep tenant-scoped lists and use 404 for inaccessible details.

**Verification criteria and result:** Tenant regression test passes: foreign detail 404, viewer create 403, own viewer read 200 and foreign list excludes the order. Dedicated viewer test also passes.

### F02 - Missing value constraints and atomic order persistence

**Severity:** High

**Severity rationale:** A routine write failure violated the core order aggregate invariant and persisted inconsistent state.

**Affected component:** Order persistence and SQL schema

**Source or object:** migrations/001_initial.sql; migrations/002_readiness.sql; src/app.ts transaction

**Observed behavior:** Direct SQL accepted negative quantity/price. An injected item-insert failure returned 500 but left one additional parent order (10 orders versus 9 before the request).

**Evidence:** evidence/baseline-tests.txt: F02 and transaction rollback failure.

**Technical impact:** Items lacked business CHECK constraints, and order/item writes autocommitted separately.

**Potential business impact:** A real operator could encounter incomplete orders or invalid quantities, requiring reconciliation. No financial loss or customer impact was measured.

**Recommended and implemented remediation:** Constrain item values in SQL; wrap order, items and idempotency state in one explicit transaction on one connection. Preserve composite tenant/creator foreign key.

**Verification criteria and result:** Independent negative quantity and price inserts each fail with SQLSTATE 23514. An injected database trigger failure leaves both order count unchanged and zero idempotency records for that key; retry succeeds. Cross-tenant creator SQL fails with 23503.

### F03 - Retries create duplicate orders

**Severity:** Medium

**Severity rationale:** Ordinary retries can corrupt business intent, but the demonstration has no irreversible external side effects.

**Affected component:** POST /orders idempotency

**Source or object:** src/app.ts; migrations/002_readiness.sql: idempotency_records

**Observed behavior:** Six concurrent baseline requests sharing one key returned six distinct order IDs.

**Evidence:** evidence/baseline-tests.txt: F03 (6 distinct IDs versus expected 1).

**Technical impact:** The baseline read but ignored the idempotency header and did not persist retry state.

**Potential business impact:** A real client retry could create duplicate fulfillment work. This application processes no payments, and no commercial outcome is claimed.

**Recommended and implemented remediation:** Require bounded keys; scope by signed tenant/user; serialize with PostgreSQL transaction advisory lock; persist payload hash and result atomically; reject changed payloads.

**Verification criteria and result:** Six concurrent retries return one ID; changed data returns 409; another tenant can reuse a key independently. A recreated app instance replays the original ID with equivalent JSON property ordering.

### F04 - Unvalidated order input

**Severity:** Medium

**Severity rationale:** Unauthenticated order access was already rejected, but authenticated callers could violate input contracts.

**Affected component:** Order body, headers and identifiers

**Source or object:** src/app.ts: application-owned route schemas

**Observed behavior:** A baseline order with quantity zero was accepted with HTTP 201. Source inspection found no order schema or UUID schema.

**Evidence:** evidence/baseline-tests.txt: F04; local-baseline source inspection.

**Technical impact:** Malformed bodies reached SQL and unbounded item collections could consume unnecessary resources. Those additional cases were source risks, not separately recorded baseline outcomes.

**Potential business impact:** In a real integration, callers could persist invalid orders or see inconsistent failures. Resource exhaustion was not tested.

**Recommended and implemented remediation:** Add strict object schemas, item/value bounds, UUID validation, key format limits and a 32 KiB request cap. Reject unknown body fields and numeric strings.

**Verification criteria and result:** Zero quantity, unknown tenant field, malformed UUID, missing key, empty/oversized arrays, numeric strings and negative prices return 400. Oversized body returns 413.

### F05 - Configuration silently accepts missing secrets

**Severity:** Medium

**Severity rationale:** Requires deployment misconfiguration; its potential authorization impact makes fail-closed startup necessary.

**Affected component:** Startup configuration

**Source or object:** src/config.ts; scripts/setup-local.mjs; .env.example

**Observed behavior:** The baseline config({}) call did not throw; source supplied a predictable fallback signing secret and deferred a missing database URL.

**Evidence:** evidence/baseline-tests.txt: F05; private baseline configuration source.

**Technical impact:** Startup could appear valid with incomplete configuration and use a predictable signing key.

**Potential business impact:** A misconfigured real deployment could authenticate forged identities if the fallback key were known. No external forgery or deployed exposure was attempted.

**Recommended and implemented remediation:** Require a PostgreSQL URL, non-placeholder secret of at least 32 characters and valid port. Generate random local database and JWT secrets in ignored .env without overwriting existing configuration.

**Verification criteria and result:** Missing config, short secret and invalid port throw. Successful running API uses generated secrets; none are included in the publication tree. Secret length checks do not prove entropy.

### F06 - Authentication passwords enter application logs

**Severity:** High

**Severity rationale:** Sensitive credential disclosure occurs during normal login attempts, without an application failure.

**Affected component:** Authentication observability

**Source or object:** src/app.ts: login and request logging

**Observed behavior:** A unique synthetic password marker appeared in captured baseline application logs.

**Evidence:** evidence/baseline-tests.txt: F06 (marker presence true versus expected false). Raw password-bearing logs were not published.

**Technical impact:** The login handler explicitly logged password text. Log access could become equivalent to credential access.

**Potential business impact:** In a real system, log readers or downstream log storage could expose reusable credentials. Only synthetic fixture data was used here.

**Recommended and implemented remediation:** Use allowlisted event/route/status/error-code fields; disable automatic request logging; exclude bodies, authorization headers and tokens.

**Verification criteria and result:** Capture test confirms the unique password marker and issued token do not appear. Public evidence contains no generated secret or raw request body. This focused check is not a universal proof of log safety.

### F07 - Readiness reports success without a database

**Severity:** Medium

**Severity rationale:** Operational misrouting is plausible during startup or database failure, but no deployed environment exists.

**Affected component:** Health and operational readiness

**Source or object:** src/app.ts: /health and /ready; compose.yaml; src/server.ts

**Observed behavior:** The baseline /ready endpoint returned 200 with a pool pointing to unavailable loopback port 1.

**Evidence:** evidence/baseline-tests.txt: F07 (200 versus expected 503).

**Technical impact:** An unconditional readiness response did not indicate whether requests could reach persistent storage.

**Potential business impact:** A real orchestrator could route requests to an instance unable to serve data. No production outage was simulated.

**Recommended and implemented remediation:** Check database availability and required migration ledger entry; return 503 on failure while retaining independent liveness. Document loopback deployment and graceful shutdown.

**Verification criteria and result:** Unavailable database produces readiness 503 and liveness 200. Healthy database and running-process smoke checks return 200. A process-level connection refusal is tested, not a live mid-transaction network partition.

### F08 - Tenant listing lacks an aligned index

**Severity:** Low

**Severity rationale:** A measured access-path gap exists, but the compact fixture showed no user-visible performance incident.

**Affected component:** Order listing access path

**Source or object:** migrations/002_readiness.sql: orders_tenant_created_idx and order_items_order_idx; scripts/query-plan.sql

**Observed behavior:** Baseline SQL had no tenant/order-time index. With the index dropped inside a rollback-only experiment, the listing query used sequential scan plus top-N sort and 207 shared-buffer hits; the corrected index scan used 6.

**Evidence:** evidence/query-plans.txt: same synthetic dataset, 20,000 extra orders, ANALYZE, LIMIT 50, PostgreSQL 17, single warm local execution per condition.

**Technical impact:** The missing-index condition examined 19,901 irrelevant rows. The composite index aligns tenant filtering and descending created_at/id order. Items also receive a parent lookup index.

**Potential business impact:** A larger real database might spend unnecessary CPU and I/O on tenant listings. No production latency or capacity target was evaluated.

**Recommended and implemented remediation:** Add aligned composite order index and item-parent index; bound listing results. Retain a reproducible EXPLAIN ANALYZE BUFFERS experiment.

**Verification criteria and result:** Observed execution time was 0.029 ms with index and 0.785 ms in the missing-index condition. These are single local observations, not a repeatable throughput claim or SLA. The entire experiment rolls back.

## Remediation priorities

Priority 1: authorization, credential log hygiene and aggregate integrity (F01, F06, F02). Priority 2: retries, input contracts, startup configuration and readiness (F03, F04, F05, F07). Priority 3: bounded/indexed access paths (F08). All eight corrections are implemented in the reviewed local tree. Priority expresses engineering judgment, not CVSS scoring.

## Implemented corrections

Tenant-filtered detail reads; admin-only order writes; strict schema validation; SQL CHECK constraints and composite foreign key; one atomic persistence transaction; durable tenant/user-scoped retry records and database locking; fail-closed configuration; random ignored local secrets; allowlisted structured logs; readiness database/migration probe; aligned indexes and bounded listing.

## Verification evidence

Recorded commands and full sanitized outputs are in docs/VERIFICATION-REPORT.md and evidence/. Final npm test: 15 tests, 15 passes, 0 failures, 0 skipped (1067.517875 ms). Original baseline: 11 tests, 3 passes, 8 failures (1048.199334 ms). New tests broaden coverage; the 11 original policy tests remain present. Baseline also failed type checking due to an unknown error type; remediation corrects this incidental build defect. An intermediate log-controller API misuse was corrected before final checks; it is not a baseline finding. At execution time, npm audit --omit=dev reported no known production dependency vulnerabilities. This point-in-time scan does not guarantee vulnerability-free software.

## Residual risks and limitations

No TLS, login throttling, password recovery, token revocation, RLS, durable deployment storage, backup/restore drills or load test. Roles remain in signed 15-minute tokens. Synchronous password hashing can block the event loop. Local database user is elevated; production requires separate least-privilege roles. Idempotency records have no retention policy. Lists have a 50-row cap and no pagination. Migration 002 rejects invalid historical rows: the local synthetic baseline was reset before applying it; a real rollout needs a repair plan. Configuration secret length does not ensure entropy. Focused tests do not cover every failure mode, shutdown race or database partition. Dependencies and runtime patches need review before release.

## Final engineering assessment

The corrected application is suitable for local portfolio review and demonstrates reproducible remediation of the stated findings. It is not approved for real customer data or commercial production use. Prepare a separate clean history for any future public release, review the candidate and PDF, select a license with owner approval, and refresh checks. No remote repository, push, deployment or public hosting was created.
