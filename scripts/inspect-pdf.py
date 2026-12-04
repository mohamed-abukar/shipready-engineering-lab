"""Render every report page and verify content; manual visual review is separate."""
from pathlib import Path
import json
import math
import pypdfium2 as pdfium
from PIL import Image, ImageDraw
from pypdf import PdfReader
import pdfplumber

pdf = 'output/pdf/shipready-production-readiness-audit.pdf'
reader = PdfReader(pdf)
assert len(reader.pages) == 8, 'Expected the complete eight-page report'
assert reader.metadata.author == 'Mohamed Abukar Mohamed Ibrahim'
texts = [' '.join(page.extract_text().split()) for page in reader.pages]
for expected in ['Mohamed Abukar Mohamed Ibrahim',
                 'Senior Software Engineer & Technical Lead', 'MSc Artificial Intelligence']:
    assert expected in texts[0], expected
assert 'Executive summary' in texts[1] and 'Executive summary' not in texts[0], 'Executive summary must follow cover'
assert 'Scope, method and architecture' in texts[2]
for expected in ['8 findings', '3 High / 4 Medium / 1 Low', '3 / 11', '15 / 15',
                 '6 requests / 1 order', '207 to 6', '11 tests', '15,',
                 'four additional coverage blocks', 'one warm local execution per condition',
                 '20,000 extra synthetic rows', 'not a production throughput benchmark']:
    assert expected in texts[1], expected
for expected in ['Authentication', 'JWT + expiry', 'Tenant / role',
                 'Transactional persistence', 'Idempotency: tenant + user + key',
                 'structured JSON logs']:
    assert expected in texts[2], expected
alltext = ' '.join(texts)
for finding in json.loads(Path('docs/findings.json').read_text()):
    # Match every detailed field from the accepted finding, ignoring PDF line wrapping.
    page = texts[3 + (int(finding['id'][1:]) - 1) // 2]
    assert finding['id'] + ' | ' + finding['severity'] + ' | ' + finding['title'] in page
    for field in ['source', 'rationale', 'observed', 'evidence', 'technical',
                  'business', 'remediation', 'verification']:
        assert ' '.join(finding[field].split()) in page, (finding['id'], field)
for expected in ['no known production dependency vulnerabilities',
                 'does not guarantee vulnerability-free software',
                 'Residual risks and limitations', 'not approved for real customer data']:
    assert expected in texts[7], expected
assert str(Path.home()) not in alltext, 'Local home path must not appear in report'
with pdfplumber.open(pdf) as document:
    for i, page in enumerate(document.pages):
        assert all(char['x0'] >= 58 and char['x1'] <= 537 and
                   char['top'] >= 45 and char['bottom'] <= 820
                   for char in page.chars), f'Text outside safe page bounds: {i+1}'
        assert 'Independent' in texts[i]
        print(f'Page {i+1}: content and text bounds verified')

doc = pdfium.PdfDocument(pdf)
images = []
Path('tmp/pdfs').mkdir(parents=True, exist_ok=True)
for i, page in enumerate(doc):
    image = page.render(scale=1.5).to_pil().convert('RGB')
    image.save(f'tmp/pdfs/page-{i+1}.png')
    image.thumbnail((300, 425))
    images.append(image)
canvas = Image.new('RGB', (1200, math.ceil(len(images) / 4) * 450), '#cbd5df')
draw = ImageDraw.Draw(canvas)
for i, image in enumerate(images):
    x, y = (i % 4) * 300, (i // 4) * 450
    canvas.paste(image, (x, y))
    draw.text((x + 10, y + 427), f'Page {i+1}', fill='black')
canvas.save('tmp/pdfs/contact-sheet.png')
print('PASS: eight rendered pages; attribution, summary order, six results, architecture, all detailed findings, disclaimers, residual risks and scan qualifications verified.')
print('Manual visual inspection of every rendered page is required separately.')
