import pathlib,json,re,statistics,concurrent.futures
import pdfplumber
BASE=pathlib.Path(__file__).resolve().parent;ROOT=BASE/'dist'
SPECS=[('1925 - Listy Sada Morii - Ozarenie.pdf',1,'Озарение. 1925',1,362),('1926 - Obshchina.pdf',2,'Община. 1926',1,275),('1929 - Agni Yoga.pdf',4,'Агни Йога. 1929',1,670),('1930 - Bespredelnost - I.pdf',5,'Беспредельность I. 1930',1,400),('1930 - Bespredelnost - II.pdf',6,'Беспредельность II. 1930',1,518),('1931 - Ierarhiya.pdf',7,'Иерархия. 1931',1,460),('1932 - Serdtze.pdf',8,'Сердце. 1932',1,600),('1933 - Mir Ognennyi - I.pdf',9,'Мир Огненный I. 1933',1,666),('1934 - Mir Ognennyi - II.pdf',10,'Мир Огненный II. 1934',1,470),('1935 - Mir Ognennyi - III.pdf',11,'Мир Огненный III. 1935',1,618),('1936 - AUM.pdf',12,'Аум. 1936',1,600),('1937 - Bratstvo.pdf',13,'Братство. 1937',1,610),('1938 - Nadzemnoe - I.pdf',14,'Надземное I. 1938',1,289),('1939 - Nadzemnoe - II.pdf',37,'Надземное II. 1939',290,589),('1940 - Nadzemnoe - III.pdf',38,'Надземное III. 1940',590,955)]
def extract(spec):
 filename,id,title,first,last=spec;all_lines=[]
 existing=ROOT/'data'/f'{id}.json'
 if existing.exists():
  data=json.loads(existing.read_text())
  if [r.get('number') for r in data]==list(range(first,last+1)) and all(r.get('source')=='pdf' for r in data):
   return {'id':id,'title':title,'url':f'/pdf/{id}','count':len(data),'sourceFile':filename}
 with pdfplumber.open(BASE.parent/filename) as pdf:
  for page in pdf.pages:
   lines=page.extract_text_lines(x_tolerance=2)
   lines=[l for l in lines if not (l['top']>page.height-65 and re.fullmatch(r'\d+',l['text'])) and not (l['top']<65 and re.fullmatch(r'[А-ЯЁA-Z\s–—IVX]+',l['text']))]
   steps=[b['top']-a['top'] for a,b in zip(lines,lines[1:]) if 5<b['top']-a['top']<30];step=statistics.median(steps) if steps else 14
   prev=None
   for line in lines:
    text=line['text'].strip()
    if prev is not None and line['top']-prev>step*1.6:all_lines.append('')
    all_lines.append(text);prev=line['top']
   pdf.pages[page.page_number-1].close()
 s='\n'.join(all_lines)
 if id==11:s=s.replace('407. Устремленная психическая энергия','408. Устремленная психическая энергия')
 # Small alternate numbers and part/chapter coordinates are reference labels, not body text.
 s=re.sub(r'^\d+\.\s*$','',s,flags=re.M)
 s=re.sub(r'^\d+,\s*[IVX]+,\s*\d+\.\s*$','',s,flags=re.M)
 s=re.sub(r'^(?:[IVX]+|ЧАСТЬ [А-ЯЁ ]+)\s*$','',s,flags=re.M)
 candidates=list(re.finditer(r'^(\d+)(?:\.[ \t]*|[ \t]+)(?=\S)',s,re.M));marks=[];expected=first
 for m in candidates:
  if int(m[1])==expected:marks.append(m);expected+=1
  if expected>last:break
 if expected!=last+1:raise ValueError(f'{filename}: expected {expected}, last {last}')
 rows=[]
 for i,m in enumerate(marks):
  body=s[m.end():marks[i+1].start() if i+1<len(marks) else len(s)]
  if i==len(marks)-1:body=re.split(r'\n(?:1\.\s*Листы|СОДЕРЖАНИЕ|Книги\s|КНИГИ\s|Серия\s)',body)[0]
  # Join printed line wrapping and page continuations; retain real paragraph gaps.
  body=re.sub(r'([А-Яа-яЁё])[-\u00ad]\s*\n\s*([а-яё])',r'\1\2',body)
  body=re.sub(r'(?<!\n)\n(?!\n)',' ',body)
  body=re.sub(r'\n{3,}','\n\n',body).strip()
  body=re.sub(r'\s+\d+,\s*[IVX]+,\s*\d+\.\s*$','',body)
  rows.append({'number':int(m[1]),'title':m[1],'url':f'/pdf/{id}/{m[1]}','text':body,'source':'pdf'})
 assert all(r['text'] for r in rows)
 (ROOT/'data'/f'{id}.json').write_text(json.dumps(rows,ensure_ascii=False))
 print(title,len(rows),'paragraphs',flush=True)
 return {'id':id,'title':title,'url':f'/pdf/{id}','count':len(rows),'sourceFile':filename}
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:books=list(pool.map(extract,SPECS))
 old=json.loads((ROOT/'catalog.json').read_text());zov=next(x for x in old if x['id']==0);grani=[x for x in old if x['title'].startswith('Грани')]
 (ROOT/'catalog.json').write_text(json.dumps([zov]+books+grani,ensure_ascii=False))
 print('COMPLETE',len(books),'PDF books',sum(x['count'] for x in books),'paragraphs',flush=True)
