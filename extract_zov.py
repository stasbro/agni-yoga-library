import pdfplumber
import statistics
import re,json,pathlib
root=pathlib.Path(__file__).parent/'dist'
pdf=pdfplumber.open('/Users/stanislavbaryshnikov/Desktop/works/далекозашли/1924 - Listy Sada Morii - Zov.pdf')
pages=[]
for page_index,page in enumerate(pdf.pages):
 extracted=[line for line in page.extract_text_lines() if line['text'].strip()!=str(page_index)]
 base=min((line['x0'] for line in extracted),default=0)
 steps=[b['top']-a['top'] for a,b in zip(extracted,extracted[1:]) if b['top']>a['top']]
 step=statistics.median(steps) if steps else 18
 lines=[]
 previous=None
 for line in extracted:
  if previous is not None and line['top']-previous>step*1.5:lines.append('')
  continuation=page_index>=7 and line['x0']>base+8 and not re.match(r'^(?:\d|Январь|Февраль|Март|Апрель|Май|Июнь|Июль|Август|Сентябрь|Октябрь|Ноябрь|Декабрь|Лондон|Нью)',line['text'])
  lines.append(('\ufff0' if continuation else '')+line['text']);previous=line['top']
 # Printed folios are the only standalone integers; they are not book paragraphs.
 lines=[x.rstrip() for x in lines if x.strip() != str(page_index)]
 pages.append('\n'.join(lines).strip())
s='\n'.join(pages)
s=re.sub(r'\n+\ufff0',' ',s)
start=s.index('1. Камень');end=s.index('1. Листы Сада',start)
s=s[start:end]
marks=list(re.finditer(r'^(\d+)\.\s',s,re.M));assert [int(m[1]) for m in marks]==list(range(1,453))
rows=[]
for i,m in enumerate(marks):
 text=s[m.end():marks[i+1].start() if i+1<len(marks) else len(s)].strip()
 # Date labels immediately before the next numbered paragraph belong to that paragraph.
 lines=text.splitlines();date=[]
 while lines and (not lines[-1].strip() or re.search(r'^(?:192[0-9]|(?:Лондон\.|Нью[–-]Йорк\.)?\s*(?:Январь|Февраль|Март|Апрель|Май|Июнь|Июль|Август|Сентябрь|Октябрь|Ноябрь|Декабрь))',lines[-1])):
  date.insert(0,lines.pop())
 text='\n'.join(lines).strip()
 row={'number':i+1,'title':str(i+1),'url':f'/pdf/zov/{i+1}','text':text,'source':'pdf'}
 if rows and rows[-1].get('nextDate'):row['date']=rows[-1].pop('nextDate')
 if date:row['nextDate']='\n'.join(date).strip()
 rows.append(row)
rows[-1].pop('nextDate',None)
intro='\n'.join(pages[5:8]).split('1. Камень')[0].strip()
rows.insert(0,{'title':'Вступление','url':'/pdf/zov/intro','text':intro,'source':'pdf'})
(root/'data/0.json').write_text(json.dumps(rows,ensure_ascii=False))
catalog=json.loads((root/'catalog.json').read_text());catalog[0]['count']=len(rows);(root/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False))
print('Imported',len(rows),'numbered PDF paragraphs')
