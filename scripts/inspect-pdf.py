from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageOps,ImageDraw
from pypdf import PdfReader
pdf='output/pdf/shipready-production-readiness-audit.pdf'
doc=pdfium.PdfDocument(pdf)
images=[]
Path('tmp/pdfs').mkdir(parents=True,exist_ok=True)
for i,page in enumerate(doc):
 im=page.render(scale=1.5).to_pil().convert('RGB');im.save(f'tmp/pdfs/page-{i+1}.png')
 thumb=im.copy();thumb.thumbnail((300,425));images.append(thumb)
canvas=Image.new('RGB',(1200,900),'#cbd5df');draw=ImageDraw.Draw(canvas)
for i,im in enumerate(images):
 x=(i%4)*300;y=(i//4)*450;canvas.paste(im,(x,y));draw.text((x+10,y+427),f'Page {i+1}',fill='black')
canvas.save('tmp/pdfs/contact-sheet.png')
reader=PdfReader(pdf)
assert len(reader.pages)==8
for i,page in enumerate(reader.pages):
 text=page.extract_text();assert 'Independent' in text
 print(f'Page {i+1}: {len(text)} extracted characters')
alltext='\n'.join(p.extract_text() for p in reader.pages)
for n in range(1,9):assert f'F{n:02}' in alltext
print('Eight pages and all finding identifiers verified. Visual review required.')
