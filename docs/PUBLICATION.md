# Publication candidate and release gate

The owner explicitly authorized public GitHub release of accepted clean candidate `d80090e57fcdfb5f9c014d77d6451a702e5937a6` under the personal account `mohamed-abukar`, repository `shipready-engineering-lab`, default branch `main`. Application deployment remains outside this authorization. The original working repository contains intentional baseline defects in Git history and must remain private/local.

The export and scan tools live only in the original private workspace; they are not distributed in the public candidate. From that private workspace, `node scripts/export-publication.mjs` copies an explicit allowlist into `publication/` and refuses to overwrite an existing directory. It excludes `.git`, `.env`, `private/`, dependencies, builds, temporary files and the export tool itself. Only corrected application source, safe synthetic fixtures, tests, documentation, sanitized evidence and the audit PDF are copied. Baseline test failures are assessment evidence; the deliberately deficient implementation is absent.

The earlier pre-license `node scripts/check-publication.mjs` scan enforced the then-unapproved license gate as well as path, credential and artifact checks. The owner's explicit MIT approval supersedes that no-license gate. The approved-release checks instead verify the exact source-only license and preserve the path, credential, history and artifact checks; results are recorded in `evidence/public-release-checks.txt`. The PDF text is separately inspected during report QA. Automated scanning complements manual review; it cannot establish the provenance of arbitrary future changes.

The candidate may have its own **fresh local Git repository** rooted in a corrected snapshot, followed only by safe local presentation revisions. Its only publication remote may be the authorized personal GitHub repository. Never add the original repository as a remote, copy its `.git`, merge its branches or push its baseline tags. The local publication snapshot has no relationship to the baseline commit.

The owner confirmed ownership/licensing rights and approved the MIT source-code license with Copyright (c) 2026 Mohamed Abukar Mohamed Ibrahim. `LICENSE` and `LICENSE-SCOPE.md` define the source-only grant. Documentation and the audit PDF are excluded; separate documentation terms are unchanged. Production dependency notices are preserved in `THIRD_PARTY_NOTICES.md`.

The final release procedure verifies the accepted commit, clean tree, personal-account identity, repository-name availability, license scope, notices, baseline exclusion and safety checks before creating a new public repository. Only the clean candidate main branch is pushed, without force or baseline tags. Remote visibility, default branch, commit, file manifest and unauthenticated README/PDF accessibility are verified afterward. Hosting the application and paid infrastructure remain unauthorized.

## Final presentation review

The accepted report remains eight pages. The final revision adds the authorized author attribution, places the executive summary immediately after the cover, adds six visual result highlights with test-suite and measurement qualifications, and expands the architecture diagram. All eight accepted findings and their detailed evidence are unchanged. Every rendered final page was inspected individually.

The refreshed readiness checks are recorded in `evidence/final-publication-readiness.txt`. Application source, migrations, tests, dependency manifests and deployment configuration were not changed. No new feature, remediation cycle, remote publishing, deployment or commercial business branding was introduced. Author attribution is intentionally included with the owner's authorization.

No presentation blocker remains. The previously pending source-license and personal GitHub publication decisions were explicitly approved for this release. Existing production limitations in the audit remain in scope as disclosed limitations, not newly requested remediation work.

## Release evidence

`evidence/public-release-checks.txt` records the local release checks. The accepted audit PDF and portfolio case study are unchanged. Prior audit and verification statements about no publication or no applied license describe their pre-release assessment state; this release record and root licensing files document the subsequently approved release.
