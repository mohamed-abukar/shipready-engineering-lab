# Verification report

**4 December 2026 | Independent fictional demonstration**

## Environment and isolation

macOS arm64; Node 24.13.0; npm 11.6.2; Docker Engine 28.5.1 / Desktop 4.49.0; PostgreSQL 17 Alpine container. Exact database version is in `evidence/environment.txt`; exact npm packages are in `evidence/dependencies.txt`. Node 24 is an LTS major, but the installed patch is not asserted to be current. No host PostgreSQL binaries were available. Existing port 5432 was occupied and was not used or changed. Project ports: API 3109, database 55439, both loopback only. Dedicated Compose network: 10.249.39.0/24.

The workspace began empty with its own Git directory. No client or employer code, database, credentials or configurations were opened. Only the newly created `shipready-lab` container was managed. Application database `shipready` and destructive synthetic test database `shipready_test` are separate. Tests enforce the exact loopback hostname, port and test database name before truncating synthetic data. No paid resources, remote repository, publication or deployment.

## Baseline commands and observations

Original baseline reference: `local-baseline` / `9a4684a`. The original repository must remain private because its history includes intentional deficiencies.

```sh
npm run db:migrate
npm test
npm run typecheck
```

At that reference, `npm test` used Node's runner without an env file and connected to the initially isolated trust-authenticated loopback fixture. It ran **11 tests: 3 passed, 8 failed, 0 skipped**, duration **1048.199334 ms**. Those failures are expected-policy assertions, not passing demonstrations of the unsafe behavior. `evidence/baseline-tests.txt` retains sanitized observed failure output.

Observed: cross-tenant detail returned 200; negative SQL values were accepted; six retry requests created six IDs; zero quantity returned 201; missing config did not throw; a synthetic password marker entered logs; an unavailable database still yielded readiness 200; a failed item insert left one extra parent order. Because an assertion stops the rest of that test, not every later assertion in the baseline test block was exercised. A separate baseline-code probe confirmed viewer creation returned 201 (`evidence/baseline-role-probe.txt`). Other invalid-input baseline risks are described as source observations rather than measured HTTP results.

Baseline type checking also failed on the Fastify error handler's `unknown` type. This incidental build defect was corrected. It is not presented as a security finding.

The original raw outputs and source probe remain ignored under `private/`; publication evidence substitutes `<workspace>` for local paths. Logs containing synthetic passwords were not exported. The baseline is reproducible from its local Git reference in a separate local checkout, using its own disposable database; do not reset or overwrite the corrected tree to demonstrate it.

The role probe was executed after correction using the retained baseline handler against the synthetic test schema:

```sh
node --env-file=.env --import tsx private/probe-baseline.ts
```

It isolates handler behavior, not a complete second run of the original database baseline.

## Corrections and final checks

The baseline contained invalid synthetic rows. Its own disposable database was recreated before migrations; no customer migration or automatic data-repair claim is made. Migration 002 fails if invalid historical values remain. Local Compose authentication was also changed from the initial trust fixture to a random password. Generated secrets are ignored and never exported.

Executed from the workspace root:

```sh
node scripts/setup-local.mjs
docker compose down
docker compose up -d --wait
docker compose exec -T db psql -U shipready -d shipready -c 'CREATE DATABASE shipready_test;'
npm run db:migrate
npm run db:migrate:test
npm run db:seed
npm run typecheck
npm run lint
npm test
npm run build
npm run openapi
npm run dev
# The running process stays in a separate terminal/session:
node scripts/smoke.mjs
npm run db:migrate
npm run db:seed
npm audit --omit=dev
npm ls --depth=0
```

Final recorded results:

| Check | Observed result | Evidence |
|---|---|---|
| TypeScript | Exit 0, no diagnostics | `evidence/typecheck.txt` |
| ESLint | Exit 0, no diagnostics | `evidence/lint.txt` |
| Node tests | **15 passed / 15 total; 0 failed, cancelled or skipped**; 1067.517875 ms | `evidence/corrected-tests.txt` |
| Build | Exit 0 | `evidence/build.txt` |
| Application and test migrations | Exit 0 | `evidence/migrate.txt`, `evidence/migrate-test.txt` |
| Seed and repeat migration/seed | Exit 0; no duplicate-key errors | `evidence/seed.txt`, `evidence/migrate-repeat.txt`, `evidence/seed-repeat.txt` |
| OpenAPI generation | Exit 0; paths verified in test | `docs/openapi.json` |
| Running HTTP process | Health and ready 200; login 200; create/retry 201 same ID; detail 200 with one item | `evidence/smoke.txt` |
| Dependency audit | Zero reported production dependency vulnerabilities at execution | `evidence/dependency-audit.txt` |
| PDF content | Eight pages; all eight finding IDs present | `evidence/pdf-check.txt` |

The final 15 tests include the original 11 policy checks and four additional coverage blocks: dedicated viewer creation, cross-tenant SQL creator integrity, persistent replay across app recreation/property ordering, and body bounds/strict types. F02 now checks negative quantities and prices independently. The rollback test injects a temporary PostgreSQL trigger failure and verifies unchanged order count, zero retry records, and subsequent successful retry. Concurrency uses six simultaneous HTTP injections sharing a key. All tests execute sequentially as blocks against the isolated test database; injection exercises real Fastify routes and real PostgreSQL. The HTTP smoke test separately exercises a listening process.

An intermediate remediation run failed because a plain object was passed to Fastify's new LogController option. It was corrected to a LogController instance. The next static checks and test run passed; the final evidence is after that correction. Raw intermediate logs are retained privately. No unresolved failed checks are being hidden as successful.

## Query-plan experiment

```sh
docker compose exec -T db psql -U shipready -d shipready_test < scripts/query-plan.sql
```

One transaction inserts 20,000 synthetic orders (100 for the selected tenant, 19,900 for the other tenant), runs ANALYZE, measures the indexed query, drops only the project index, measures the same query without it, and rolls everything back. Existing synthetic rows also contribute: the recorded query selected from 20,006 rows, matching 105 and excluding 19,901 in the no-index scan. No external/customer dataset was used.

| Condition | Plan | Shared-buffer hits | Observed execution |
|---|---|---:|---:|
| Corrected index | Index Scan + Limit | 6 | 0.029 ms |
| Baseline-equivalent missing index | Sequential Scan + top-N sort + Limit | 207 | 0.785 ms |

These are single warm local runs, indexed first, with no repetition or randomized ordering. Full plans and planning times are in `evidence/query-plans.txt`. This demonstrates a changed access path and reduced buffer work under stated conditions, not a production speedup factor, throughput benchmark or service-level guarantee. The no-index condition uses the corrected schema/data with the order-list index temporarily removed; it is not a claim of a full baseline application benchmark.

## Document verification

The local bundled Python runtime supplied ReportLab, pypdf, Pillow and pypdfium2. Commands (use your own Python environment with these packages elsewhere):

```sh
python3 scripts/generate-report.py
python3 scripts/inspect-pdf.py
```

The system Python lacked ReportLab. Initial Poppler rendering emitted a fontconfig error; pypdfium2 provided rendered PNGs instead. All eight final pages were inspected in a contact sheet and detailed views. Typography was enlarged before the final inspection. No clipping, overlapping content, unreadable table, missing finding, or page-number defect was observed. Intermediate PNGs are ignored under `tmp/pdfs/`.

## Publication candidate verification

The separately exported candidate was independently installed with `npm ci`. From `publication/`, the following checks succeeded:

```sh
npm ci
npm run typecheck
npm run lint
node --env-file=../.env --import tsx --test test/*.test.ts
npm run build
```

The existing parent environment was read for this local validation only; no environment file or secret was copied into the candidate. Publication-source tests passed **15 / 15**, zero failures or skips, duration **1040.907875 ms**. Dependency install, type checking, linting and build succeeded. The temporary candidate `node_modules/` and `dist/` were removed afterward. The candidate's eventual user setup is the standalone README procedure, which creates fresh local secrets; that separate fresh-container startup was not repeated for a second time.

Sanitized results are in `evidence/publication-checks.txt`; the final scan is in `evidence/publication-scan.txt`. The candidate Git history is rooted in the corrected snapshot, followed only by local presentation revisions, and has no remotes. The original local baseline history is absent. No actual push, remote creation, hosting or license application occurred.

## Outstanding limitations

The architecture document and audit list production omissions: TLS, throttling, token revocation, asynchronous password hashing, least-privilege roles, durable storage, recovery drills, RLS, retention, pagination and representative load tests. A focused log marker check is not a comprehensive data-leak audit. Real network partitions, deploy rollback, graceful-shutdown races and cross-process load have not been tested. No independent security review or production readiness certification is claimed.

## Final report presentation and publication-readiness review

The accepted engineering scope and all eight findings are unchanged. The final PDF has the authorized author attribution, executive summary on page 2, six visual result highlights, an expanded request-lifecycle diagram, improved spacing, and point-in-time dependency-scan wording. The original 3/11 baseline and accepted 15/15 remediation suite are distinct suite runs; no same-size before/after test comparison is implied. The documented 207-to-6 buffer-hit result remains a single local synthetic experiment; the experiment was not rerun or promoted to a production performance claim.

Executed after the presentation update:

```sh
python3 scripts/generate-report.py
python3 scripts/inspect-pdf.py
npm audit --omit=dev
npm run typecheck
npm run lint
npm run build
npm test
node scripts/check-publication.mjs
```

Python commands used the previously identified local bundled runtime. Automated PDF checks verify all eight pages, cover attribution and metadata, page-2 summary, six result highlights, architecture labels, every detailed finding field, residual risks, disclaimers, dependency-scan qualifications and safe text bounds. All eight final rendered PNGs were then inspected individually: no clipping, overlap, missing content or illegible text was observed.

The readiness rerun passed **15 tests out of 15**, with **0 failures, 0 cancelled and 0 skipped**, in **1055.343917 ms**. Type checking, linting and build exited successfully. The refreshed production-dependency audit reported **no known production dependency vulnerabilities at execution time**; this is a point-in-time result and does not guarantee vulnerability-free software. Outputs and completion checks are in `evidence/final-publication-readiness.txt`; detailed PDF checks are in `evidence/pdf-check.txt`.

The corrected application source, migrations, tests, manifests, configuration and OpenAPI were byte-identical to the accepted implementation. Presentation changes were copied into the clean candidate and its PDF hash was checked against the reviewed PDF. Current files and reachable local publication Git blobs were checked for local paths, private key material and known generated local secrets. The deliberately deficient baseline commit is absent from the candidate. No remotes, remote publication, new features, production deployment, applied license or commercial business branding were introduced.

Release decisions still require owner license selection and explicit permission for any remote action. The prior fresh-container setup limitation and documented production omissions remain disclosed; neither was expanded into a new engineering cycle.
