"""Generate matching Markdown and eight-page PDF audit using local ReportLab."""
from pathlib import Path
import json
from html import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

findings = [
 dict(id='F01',title='Tenant and role authorization gaps',severity='High',component='Order route authorization',source='src/app.ts: order detail and creation handlers',observed='A Cedar token retrieved a Juniper order with HTTP 200 instead of 404. A separate baseline viewer probe created an order with HTTP 201 instead of 403.',evidence='evidence/baseline-tests.txt (F01); evidence/baseline-role-probe.txt.',technical='The detail lookup used only the order UUID. Creation accepted any authenticated role.',business='In a real hosted service, another tenant could disclose order details if an identifier became known, and read-only staff could submit orders. These are hypothetical impacts; no real records were involved.',rationale='Cross-tenant confidentiality and explicit role boundaries were both bypassed with ordinary authenticated requests.',remediation='Filter detail reads by signed tenant identity; require admin role for creation. Keep tenant-scoped lists and use 404 for inaccessible details.',verification='Tenant regression test passes: foreign detail 404, viewer create 403, own viewer read 200 and foreign list excludes the order. Dedicated viewer test also passes.'),
 dict(id='F02',title='Missing value constraints and atomic order persistence',severity='High',component='Order persistence and SQL schema',source='migrations/001_initial.sql; migrations/002_readiness.sql; src/app.ts transaction',observed='Direct SQL accepted negative quantity/price. An injected item-insert failure returned 500 but left one additional parent order (10 orders versus 9 before the request).',evidence='evidence/baseline-tests.txt: F02 and transaction rollback failure.',technical='Items lacked business CHECK constraints, and order/item writes autocommitted separately.',business='A real operator could encounter incomplete orders or invalid quantities, requiring reconciliation. No financial loss or customer impact was measured.',rationale='A routine write failure violated the core order aggregate invariant and persisted inconsistent state.',remediation='Constrain item values in SQL; wrap order, items and idempotency state in one explicit transaction on one connection. Preserve composite tenant/creator foreign key.',verification='Independent negative quantity and price inserts each fail with SQLSTATE 23514. An injected database trigger failure leaves both order count unchanged and zero idempotency records for that key; retry succeeds. Cross-tenant creator SQL fails with 23503.'),
 dict(id='F03',title='Retries create duplicate orders',severity='Medium',component='POST /orders idempotency',source='src/app.ts; migrations/002_readiness.sql: idempotency_records',observed='Six concurrent baseline requests sharing one key returned six distinct order IDs.',evidence='evidence/baseline-tests.txt: F03 (6 distinct IDs versus expected 1).',technical='The baseline read but ignored the idempotency header and did not persist retry state.',business='A real client retry could create duplicate fulfillment work. This application processes no payments, and no commercial outcome is claimed.',rationale='Ordinary retries can corrupt business intent, but the demonstration has no irreversible external side effects.',remediation='Require bounded keys; scope by signed tenant/user; serialize with PostgreSQL transaction advisory lock; persist payload hash and result atomically; reject changed payloads.',verification='Six concurrent retries return one ID; changed data returns 409; another tenant can reuse a key independently. A recreated app instance replays the original ID with equivalent JSON property ordering.'),
 dict(id='F04',title='Unvalidated order input',severity='Medium',component='Order body, headers and identifiers',source='src/app.ts: application-owned route schemas',observed='A baseline order with quantity zero was accepted with HTTP 201. Source inspection found no order schema or UUID schema.',evidence='evidence/baseline-tests.txt: F04; local-baseline source inspection.',technical='Malformed bodies reached SQL and unbounded item collections could consume unnecessary resources. Those additional cases were source risks, not separately recorded baseline outcomes.',business='In a real integration, callers could persist invalid orders or see inconsistent failures. Resource exhaustion was not tested.',rationale='Unauthenticated order access was already rejected, but authenticated callers could violate input contracts.',remediation='Add strict object schemas, item/value bounds, UUID validation, key format limits and a 32 KiB request cap. Reject unknown body fields and numeric strings.',verification='Zero quantity, unknown tenant field, malformed UUID, missing key, empty/oversized arrays, numeric strings and negative prices return 400. Oversized body returns 413.'),
 dict(id='F05',title='Configuration silently accepts missing secrets',severity='Medium',component='Startup configuration',source='src/config.ts; scripts/setup-local.mjs; .env.example',observed='The baseline config({}) call did not throw; source supplied a predictable fallback signing secret and deferred a missing database URL.',evidence='evidence/baseline-tests.txt: F05; private baseline configuration source.',technical='Startup could appear valid with incomplete configuration and use a predictable signing key.',business='A misconfigured real deployment could authenticate forged identities if the fallback key were known. No external forgery or deployed exposure was attempted.',rationale='Requires deployment misconfiguration; its potential authorization impact makes fail-closed startup necessary.',remediation='Require a PostgreSQL URL, non-placeholder secret of at least 32 characters and valid port. Generate random local database and JWT secrets in ignored .env without overwriting existing configuration.',verification='Missing config, short secret and invalid port throw. Successful running API uses generated secrets; none are included in the publication tree. Secret length checks do not prove entropy.'),
 dict(id='F06',title='Authentication passwords enter application logs',severity='High',component='Authentication observability',source='src/app.ts: login and request logging',observed='A unique synthetic password marker appeared in captured baseline application logs.',evidence='evidence/baseline-tests.txt: F06 (marker presence true versus expected false). Raw password-bearing logs were not published.',technical='The login handler explicitly logged password text. Log access could become equivalent to credential access.',business='In a real system, log readers or downstream log storage could expose reusable credentials. Only synthetic fixture data was used here.',rationale='Sensitive credential disclosure occurs during normal login attempts, without an application failure.',remediation='Use allowlisted event/route/status/error-code fields; disable automatic request logging; exclude bodies, authorization headers and tokens.',verification='Capture test confirms the unique password marker and issued token do not appear. Public evidence contains no generated secret or raw request body. This focused check is not a universal proof of log safety.'),
 dict(id='F07',title='Readiness reports success without a database',severity='Medium',component='Health and operational readiness',source='src/app.ts: /health and /ready; compose.yaml; src/server.ts',observed='The baseline /ready endpoint returned 200 with a pool pointing to unavailable loopback port 1.',evidence='evidence/baseline-tests.txt: F07 (200 versus expected 503).',technical='An unconditional readiness response did not indicate whether requests could reach persistent storage.',business='A real orchestrator could route requests to an instance unable to serve data. No production outage was simulated.',rationale='Operational misrouting is plausible during startup or database failure, but no deployed environment exists.',remediation='Check database availability and required migration ledger entry; return 503 on failure while retaining independent liveness. Document loopback deployment and graceful shutdown.',verification='Unavailable database produces readiness 503 and liveness 200. Healthy database and running-process smoke checks return 200. A process-level connection refusal is tested, not a live mid-transaction network partition.'),
 dict(id='F08',title='Tenant listing lacks an aligned index',severity='Low',component='Order listing access path',source='migrations/002_readiness.sql: orders_tenant_created_idx and order_items_order_idx; scripts/query-plan.sql',observed='Baseline SQL had no tenant/order-time index. With the index dropped inside a rollback-only experiment, the listing query used sequential scan plus top-N sort and 207 shared-buffer hits; the corrected index scan used 6.',evidence='evidence/query-plans.txt: same synthetic dataset, 20,000 extra orders, ANALYZE, LIMIT 50, PostgreSQL 17, single warm local execution per condition.',technical='The missing-index condition examined 19,901 irrelevant rows. The composite index aligns tenant filtering and descending created_at/id order. Items also receive a parent lookup index.',business='A larger real database might spend unnecessary CPU and I/O on tenant listings. No production latency or capacity target was evaluated.',rationale='A measured access-path gap exists, but the compact fixture showed no user-visible performance incident.',remediation='Add aligned composite order index and item-parent index; bound listing results. Retain a reproducible EXPLAIN ANALYZE BUFFERS experiment.',verification='Observed execution time was 0.029 ms with index and 0.785 ms in the missing-index condition. These are single local observations, not a repeatable throughput claim or SLA. The entire experiment rolls back.')
]
Path('docs/findings.json').write_text(json.dumps(findings,indent=2)+'\n')
intro={
 'Executive summary':'Eight verified or evidence-backed engineering findings were corrected in a self-authored fictional order API. The final suite passed 15 tests, while the original 11-test baseline run passed 3 and failed 8 expected-policy checks. Type checking, linting, build, migrations, seed, running HTTP smoke checks and dependency audit completed successfully. The result demonstrates a focused audit/remediation workflow; it is not production certification.',
 'Assessment scope':'One independently created TypeScript/Fastify API, PostgreSQL schema, local Compose configuration, regression tests and documentation. Synthetic tenants and users only. No customer engagement, employer code, external financial integration, remote deployment or publication. Scope excludes penetration testing, load certification and operational resilience validation.',
 'Methodology':'Create a deliberately limited private baseline; inspect its source and schema; run focused expected-policy tests; capture failures; retain local-baseline Git tag; correct the implementation; rerun checks against isolated PostgreSQL. A separate source-retained baseline probe confirms viewer creation. For indexing, compare current and missing-index conditions on identical synthetic data inside a rolled-back transaction. Distinguish actual observations from hypothetical business consequences.',
 'Application architecture':'A loopback HTTP caller reaches Fastify schemas, JWT authentication and tenant/role checks. Parameterized SQL uses a PostgreSQL pool. A single connection transaction persists order, items and retry record. PostgreSQL constraints enforce item values and tenant/creator references. JSON logs contain allowlisted operational fields. The disposable local database and destructive test database are separate.',
 'Remediation priorities':'Priority 1: authorization, credential log hygiene and aggregate integrity (F01, F06, F02). Priority 2: retries, input contracts, startup configuration and readiness (F03, F04, F05, F07). Priority 3: bounded/indexed access paths (F08). All eight corrections are implemented in the reviewed local tree. Priority expresses engineering judgment, not CVSS scoring.',
 'Implemented corrections':'Tenant-filtered detail reads; admin-only order writes; strict schema validation; SQL CHECK constraints and composite foreign key; one atomic persistence transaction; durable tenant/user-scoped retry records and database locking; fail-closed configuration; random ignored local secrets; allowlisted structured logs; readiness database/migration probe; aligned indexes and bounded listing.',
 'Verification evidence':'Recorded commands and full sanitized outputs are in docs/VERIFICATION-REPORT.md and evidence/. Final npm test: 15 tests, 15 passes, 0 failures, 0 skipped (1067.517875 ms). Original baseline: 11 tests, 3 passes, 8 failures (1048.199334 ms). New tests broaden coverage; the 11 original policy tests remain present. Baseline also failed type checking due to an unknown error type; remediation corrects this incidental build defect. An intermediate log-controller API misuse was corrected before final checks; it is not a baseline finding. At execution time, npm audit --omit=dev reported no known production dependency vulnerabilities. This point-in-time scan does not guarantee vulnerability-free software.',
 'Residual risks and limitations':'No TLS, login throttling, password recovery, token revocation, RLS, durable deployment storage, backup/restore drills or load test. Roles remain in signed 15-minute tokens. Synchronous password hashing can block the event loop. Local database user is elevated; production requires separate least-privilege roles. Idempotency records have no retention policy. Lists have a 50-row cap and no pagination. Migration 002 rejects invalid historical rows: the local synthetic baseline was reset before applying it; a real rollout needs a repair plan. Configuration secret length does not ensure entropy. Focused tests do not cover every failure mode, shutdown race or database partition. Dependencies and runtime patches need review before release.',
 'Final engineering assessment':'The corrected application is suitable for local portfolio review and demonstrates reproducible remediation of the stated findings. It is not approved for real customer data or commercial production use. Prepare a separate clean history for any future public release, review the candidate and PDF, select a license with owner approval, and refresh checks. No remote repository, push, deployment or public hosting was created.'}
AUTHOR = 'Mohamed Abukar Mohamed Ibrahim'
ROLE = 'Senior Software Engineer & Technical Lead'
QUALIFICATION = 'MSc Artificial Intelligence'
RESULTS = [
    ('8 findings', 'Documented and remediated'),
    ('3 High / 4 Medium / 1 Low', 'Contextual severity distribution'),
    ('3 / 11', 'Original baseline tests passed'),
    ('15 / 15', 'Corrected implementation tests passed'),
    ('6 requests / 1 order', 'Concurrent retries after remediation'),
    ('207 to 6', 'PostgreSQL shared-buffer hits'),
]
SUITE_NOTE = ('The original suite contained 11 tests; the corrected suite contained 15, '
              'including four additional coverage blocks. These are separate suite results.')
EXPERIMENT_NOTE = ('Buffer counts come from one warm local execution per condition with '
                   '20,000 extra synthetic rows; indexed query ran first. This is not a '
                   'production throughput benchmark or performance guarantee.')

md = ['# Production-readiness audit', '',
      '**Independent engineering demonstration | Fictional application | 4 December 2026**', '',
      AUTHOR, '', ROLE, '', QUALIFICATION, '',
      'Self-authored assessment, not an actual customer engagement or independent security certification.', '',
      '## Executive summary', '', intro['Executive summary'], '',
      '### Observed results', '', '| Measure | Recorded result |', '|---|---|']
for value, label in RESULTS:
    md.append(f'| {label} | {value} |')
md += ['', SUITE_NOTE, '', EXPERIMENT_NOTE, '']
for name in ['Assessment scope', 'Methodology', 'Application architecture']:
    md += ['## ' + name, '', intro[name], '']
md += ['## Findings summary', '', '| ID | Finding | Severity | Status |', '|---|---|---|---|']
for f in findings:
    md.append(f"| {f['id']} | {f['title']} | {f['severity']} | Corrected; focused evidence recorded |")
md += ['', 'Severity distribution: 3 High, 4 Medium, 1 Low. Severity is contextual engineering judgment; no CVSS or certification is claimed.', '', '## Detailed findings', '']
for f in findings:
    md += ['### ' + f['id'] + ' - ' + f['title'], '']
    for key, label in [('severity', 'Severity'), ('rationale', 'Severity rationale'),
                       ('component', 'Affected component'), ('source', 'Source or object'),
                       ('observed', 'Observed behavior'), ('evidence', 'Evidence'),
                       ('technical', 'Technical impact'), ('business', 'Potential business impact'),
                       ('remediation', 'Recommended and implemented remediation'),
                       ('verification', 'Verification criteria and result')]:
        md += [f'**{label}:** {f[key]}', '']
for name in ['Remediation priorities', 'Implemented corrections', 'Verification evidence',
             'Residual risks and limitations', 'Final engineering assessment']:
    md += ['## ' + name, '', intro[name], '']
Path('docs/PRODUCTION-READINESS-AUDIT.md').write_text('\n'.join(md))

navy = colors.HexColor('#17304b')
teal = colors.HexColor('#16766c')
gray = colors.HexColor('#52616f')
pale = colors.HexColor('#eff4f7')
rule = colors.HexColor('#ccd6df')
styles = getSampleStyleSheet()
for name, options in {
    'BodyAudit': dict(fontName='Helvetica', fontSize=10.5, leading=15, spaceAfter=8, textColor=navy),
    'SmallAudit': dict(fontName='Helvetica', fontSize=10, leading=14, spaceAfter=6, textColor=navy),
    'NoteAudit': dict(fontName='Helvetica', fontSize=8.5, leading=11.5, spaceAfter=6, textColor=gray),
    'TitleAudit': dict(fontName='Helvetica-Bold', fontSize=32, leading=38, spaceAfter=20, textColor=navy),
    'HeadAudit': dict(fontName='Helvetica-Bold', fontSize=19, leading=24, spaceAfter=14, textColor=navy),
    'SubAudit': dict(fontName='Helvetica-Bold', fontSize=12, leading=16, spaceBefore=10, spaceAfter=7, textColor=teal),
    'AuthorAudit': dict(fontName='Helvetica-Bold', fontSize=16, leading=22, spaceAfter=8, textColor=navy),
    'MetricAudit': dict(fontName='Helvetica-Bold', fontSize=21, leading=26, spaceAfter=3, textColor=navy),
    'MetricCompact': dict(fontName='Helvetica-Bold', fontSize=13, leading=20, spaceAfter=3, textColor=navy),
    'RegisterAudit': dict(fontName='Helvetica', fontSize=9, leading=12, spaceAfter=0, textColor=navy),
}.items():
    styles.add(ParagraphStyle(name=name, **options))


def p(text, style='BodyAudit'):
    return Paragraph(escape(text), styles[style])


def rich(label, text):
    return Paragraph('<b>' + escape(label) + ':</b> ' + escape(text), styles['SmallAudit'])


def results_summary():
    rows = []
    for offset in range(0, len(RESULTS), 2):
        cells = []
        for value, label in RESULTS[offset:offset + 2]:
            metric_style = 'MetricCompact' if len(value) > 12 else 'MetricAudit'
            cells.append([p(value, metric_style), p(label, 'NoteAudit')])
        rows.append([cells[0], '', cells[1]])
    table = Table(rows, colWidths=[231.5, 12, 231.5], rowHeights=[65, 65, 65])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), pale),
        ('BACKGROUND', (2, 0), (2, -1), pale),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LINEBELOW', (0, 0), (0, 1), 3, colors.white),
        ('LINEBELOW', (2, 0), (2, 1), 3, colors.white),
    ]))
    return table


def architecture_diagram():
    drawing = Drawing(475, 260)

    def box(x, y, width, height, title, detail=None, fill=pale):
        drawing.add(Rect(x, y, width, height, rx=4, fillColor=fill, strokeColor=navy, strokeWidth=.7))
        drawing.add(String(x + width / 2, y + height / 2 + (4 if detail else -3), title,
                           fontName='Helvetica-Bold', fontSize=9, textAnchor='middle', fillColor=navy))
        if detail:
            drawing.add(String(x + width / 2, y + height / 2 - 10, detail,
                               fontName='Helvetica', fontSize=8, textAnchor='middle', fillColor=gray))

    def arrow(points):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            drawing.add(Line(x1, y1, x2, y2, strokeColor=teal, strokeWidth=1.3))
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        if x2 > x1:
            tip = [x2, y2, x2 - 5, y2 + 3, x2 - 5, y2 - 3]
        else:
            tip = [x2, y2, x2 - 3, y2 + 5, x2 + 3, y2 + 5]
        drawing.add(Polygon(tip, fillColor=teal, strokeColor=teal))

    box(0, 205, 100, 44, 'Local caller', 'Loopback HTTP')
    box(125, 205, 100, 44, 'Authentication', 'JWT + expiry')
    box(250, 205, 100, 44, 'Fastify API', 'Input schemas')
    box(375, 205, 100, 44, 'Tenant / role', 'Signed identity')
    for start in [100, 225, 350]:
        arrow([(start, 227), (start + 25, 227)])
    drawing.add(Rect(0, 45, 330, 130, rx=4, fillColor=colors.white, strokeColor=navy, strokeWidth=.7))
    drawing.add(String(165, 156, 'Transactional persistence - one connection', fontName='Helvetica-Bold',
                       fontSize=10, textAnchor='middle', fillColor=navy))
    box(12, 104, 306, 36, 'Idempotency: tenant + user + key', 'Advisory lock / payload hash / replay')
    drawing.add(String(165, 86, 'Orders + items + retry record', fontName='Helvetica',
                       fontSize=10, textAnchor='middle', fillColor=navy))
    drawing.add(String(165, 65, 'COMMIT together / ROLLBACK on failure', fontName='Helvetica',
                       fontSize=9, textAnchor='middle', fillColor=gray))
    arrow([(425, 205), (425, 189), (165, 189), (165, 175)])
    box(365, 83, 110, 55, 'PostgreSQL 17', 'Constraints + indexes')
    arrow([(330, 110), (365, 110)])
    box(0, 0, 475, 28, 'Across the lifecycle: structured JSON logs with allowlisted events, route, status and error code')
    arrow([(165, 45), (165, 28)])
    return drawing


story = [Spacer(1, 38), p('SHIPREADY ENGINEERING LAB', 'SubAudit'), Spacer(1, 16),
         p('Backend production-readiness assessment', 'TitleAudit'),
         p('Independent engineering demonstration', 'HeadAudit'),
         p('Fictional multi-tenant order management API'), Spacer(1, 40),
         p('Prepared by', 'SubAudit'), p(AUTHOR, 'AuthorAudit'), p(ROLE), p(QUALIFICATION),
         Spacer(1, 35), p('Assessment date: 4 December 2026'),
         p('Prepared for portfolio review. This self-authored assessment is not an actual customer engagement, independent security audit, certification or production approval.'),
         p('No customer data, external payment processing, paid infrastructure or public deployment.'), PageBreak()]

# Page 2: the executive summary immediately follows the cover.
story += [p('Executive summary', 'HeadAudit'), p(intro['Executive summary']),
          p('Observed results', 'SubAudit'), results_summary(), Spacer(1, 8),
          p(SUITE_NOTE, 'NoteAudit'), p(EXPERIMENT_NOTE, 'NoteAudit'),
          p('Findings register', 'SubAudit')]
data = [[p('ID', 'RegisterAudit'), p('Finding', 'RegisterAudit'), p('Severity', 'RegisterAudit')]]
for f in findings:
    data.append([p(f['id'], 'RegisterAudit'), p(f['title'], 'RegisterAudit'), p(f['severity'], 'RegisterAudit')])
register = Table(data, colWidths=[35, 380, 60])
register.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dfe9ef')),
    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, pale]),
    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ('LEFTPADDING', (0, 0), (-1, -1), 7),
    ('TOPPADDING', (0, 0), (-1, -1), 5),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ('LINEBELOW', (0, 0), (-1, 0), .6, navy),
]))
story += [register, Spacer(1, 8), p(intro['Remediation priorities'], 'NoteAudit'), PageBreak()]

# Page 3: scope and a request-flow architecture view.
story.append(p('Scope, method and architecture', 'HeadAudit'))
for name in ['Assessment scope', 'Methodology']:
    story += [p(name, 'SubAudit'), p(intro[name])]
story += [p('Application architecture', 'SubAudit'), p(intro['Application architecture']),
          Spacer(1, 6), architecture_diagram(), Spacer(1, 10),
          p('Diagram: authenticated order routes; login issues the token. Topology: host API on loopback 3109; dedicated PostgreSQL on loopback 55439. Separate application and test databases. Local database storage is disposable.', 'NoteAudit'), PageBreak()]

# Pages 4-7: preserve every finding and its supporting evidence.
for pair in range(4):
    story.append(p(f'Detailed findings {pair * 2 + 1}-{pair * 2 + 2}', 'HeadAudit'))
    for f in findings[pair * 2:pair * 2 + 2]:
        story.append(p(f['id'] + ' | ' + f['severity'] + ' | ' + f['title'], 'SubAudit'))
        for key, label in [('source', 'Affected source'), ('rationale', 'Severity rationale'),
                           ('observed', 'Observed'), ('evidence', 'Evidence'),
                           ('technical', 'Technical impact'), ('business', 'Potential business impact'),
                           ('remediation', 'Correction'), ('verification', 'Verification')]:
            story.append(rich(label, f[key]))
        story.append(Spacer(1, 8))
    story.append(PageBreak())

# Page 8: keep the evidence qualifications and residual risks explicit.
story.append(p('Verification and final assessment', 'HeadAudit'))
for name in ['Implemented corrections', 'Verification evidence', 'Residual risks and limitations',
             'Final engineering assessment']:
    story += [p(name, 'SubAudit'), p(intro[name])]


def footer(canvas, doc):
    canvas.setStrokeColor(rule)
    canvas.line(60, 42, 535, 42)
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(gray)
    canvas.drawString(60, 29, 'SHIPREADY | Independent fictional engineering demonstration')
    canvas.drawRightString(535, 29, str(doc.page))


Path('output/pdf').mkdir(parents=True, exist_ok=True)
SimpleDocTemplate(
    'output/pdf/shipready-production-readiness-audit.pdf', pagesize=(595.28, 841.89),
    rightMargin=60, leftMargin=60, topMargin=48, bottomMargin=58,
    title='ShipReady - Independent Production Readiness Demonstration', author=AUTHOR,
).build(story, onFirstPage=footer, onLaterPages=footer)
print('Generated matching Markdown audit, findings data and PDF.')
