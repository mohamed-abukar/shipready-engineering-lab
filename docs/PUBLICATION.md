# Publication candidate and release gate

No external publication is authorized or performed. The original working repository contains intentional baseline defects in Git history and must remain private/local.

The export and scan tools live only in the original private workspace; they are not distributed in the public candidate. From that private workspace, `node scripts/export-publication.mjs` copies an explicit allowlist into `publication/` and refuses to overwrite an existing directory. It excludes `.git`, `.env`, `private/`, dependencies, builds, temporary files and the export tool itself. Only corrected application source, safe synthetic fixtures, tests, documentation, sanitized evidence and the audit PDF are copied. Baseline test failures are assessment evidence; the deliberately deficient implementation is absent.

`node scripts/check-publication.mjs` scans for local paths, private key material, known generated local secrets, forbidden artifacts and a license accidentally applied without approval. The PDF text is separately inspected during report QA. Automated scanning complements manual review; it cannot establish the provenance of arbitrary future changes.

The candidate may have its own **fresh local Git repository** with a single corrected snapshot. It must have no remotes. Never add the original repository as a remote, copy its `.git`, merge its branches or push its baseline tags. The local publication snapshot has no relationship to the baseline commit.

Recommended license: MIT, for a permissive portfolio code example. **No license file or package license field has been applied.** The owner must choose and approve the license before public release.

Before release: review the code, audit, synthetic fixtures and scan report; refresh Node 24 patches and dependency checks; choose a license; check README startup in a clean environment; obtain explicit approval for any remote repository, push or hosting action. A local candidate is not an authorization to publish.
