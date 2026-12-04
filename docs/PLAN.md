# Scope and workspace verification

Independent fictional engineering demonstration. Work began in the designated empty workspace with its own `.git`, no commits, no remote publication, and no application files. No employer or customer repository was opened. All application code and documentation were created here.

Budget: a compact implementation intended for 2-3 hours of human review and coordination. One process, one database, no frontend, paid services, external integrations or infrastructure provisioning. Eight findings are sufficient; feature expansion is out of scope.

Plan: verify tooling and ports; create functional educational baseline; run expected-policy tests; retain local baseline tag; correct verified defects; run static checks and isolated PostgreSQL tests; collect sanitized evidence; prepare audit, case study and PDF; export corrected files without Git history.

Observed tools: Node 24.13.0, npm 11.6.2, Docker Engine 28.5.1 / Docker Desktop 4.49.0. Host PostgreSQL binaries were not found. Existing port 5432 was occupied; 55439 and 3109 were available. Only project containers are managed. Default Docker address pools were exhausted; a dedicated 10.249.39.0/24 project network succeeded. No existing network or service was changed.

Private educational reference: `local-baseline` at `9a4684a`. Never publish the working repository's history. `publication/` is the only candidate for public release. No license is applied; MIT is recommended pending owner approval.
