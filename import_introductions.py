from import_pdfs import SPECS,BASE,ROOT
import pdfplumber,re,json,concurrent.futures

def intro(spec):
 filename,id,title,first,last=spec;lines=[];done=False
 with pdfplumber.open(BASE.parent/filename) as pdf:
  for page in pdf.pages[:20]:
   for line in page.extract_text_lines(x_tolerance=2):
    text=line['text'].strip()
    if re.match(rf'^{first}\.[ \t]*\S',text):done=True;break
    if line['top']>page.height-65 and text.isdigit():continue
    lines.append(text)
   if done:break
 if not done:raise ValueError(filename)
 # Everything before the publication year is title-page and edition metadata.
 marker=max((i for i,t in enumerate(lines) if re.fullmatch(r'20\d{2}',t)),default=-1)
 lines=lines[marker+1:]
 lines=[t for t in lines if not re.fullmatch(r'[А-ЯЁA-ZIVX\s\d.]+',t) and not re.match(r'^(?:Часть [IVX]+|\d+,\s*[IVX]+,)',t)]
 text='\n'.join(lines).strip();text=re.sub(r'([А-Яа-яЁё])[-\u00ad]\n([а-яё])',r'\1\2',text);text=re.sub(r'(?<![.!?…:»])\n',' ',text)
 path=ROOT/'data'/f'{id}.json';rows=json.loads(path.read_text());rows=[r for r in rows if r.get('number')]
 if text and re.search(r'[а-яё]{3}',text):rows.insert(0,{'title':'Вступление','url':f'/pdf/{id}/intro','text':text,'source':'pdf'})
 path.write_text(json.dumps(rows,ensure_ascii=False));print(title,'introduction:',bool(text),flush=True)
 return id,len(rows)
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:counts=dict(pool.map(intro,SPECS))
 catalog=json.loads((ROOT/'catalog.json').read_text())
 for b in catalog:
  if b['id'] in counts:b['count']=counts[b['id']]
 (ROOT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False))
