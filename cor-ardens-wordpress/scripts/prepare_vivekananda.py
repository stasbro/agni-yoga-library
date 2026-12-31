from pathlib import Path
from pypdf import PdfReader
import json
d=PdfReader(next((Path.home()/'Downloads').glob('Vivekan*pdf')))
work=Path("runtime/import/yoga")
work.mkdir(exist_ok=True,parents=True)
def outline(items):
 for t in items:
  if isinstance(t,list):yield from outline(t)
  else:yield d.get_destination_page_number(t)+1,t.title
toc=list(outline(d.outline))
out=[];raw=[]
for p in d.pages:
 a=[]
 def grab(s,cm,tm,font,sz):
  if s.strip():a.append([round(tm[4]*cm[0]+cm[4],1),round(tm[5]*cm[3]+cm[5],1),s.strip()])
 raw.append(p.extract_text(visitor_text=grab))
 out.append(a)
(work/'raw.json').write_text(json.dumps([toc,raw],ensure_ascii=False))
(work/'lines.json').write_text(json.dumps(out,ensure_ascii=False))
