"""Import the Grani edition authorized by the site owner; keep legacy routes intact."""
from pathlib import Path
import json,re,collections
from import_library import content,blocks,Node
ROOT=Path(__file__).resolve().parent/'dist'
SOURCES=Path('/tmp/ay-grani-sources')
MONTHS={'окот':'октября','сект':'сентября','ноябрь':'ноября','янв':'января','фев':'февраля','февр':'февраля','мар':'марта','март':'марта','апр':'апреля','май':'мая','мая':'мая','июн':'июня','июнь':'июня','июл':'июля','июль':'июля','авг':'августа','сен':'сентября','сент':'сентября','окт':'октября','ноя':'ноября','нояб':'ноября','дек':'декабря'}
FIXED_STARTS={('1953','Сын Мой, не сказка, но действительность.'):262,('1953','Владыка Ведущий! Чем ближе'):315,('1953','Пространство! Великое Лоно'):322}
def text(node):
 if not isinstance(node,Node):return node
 if node.tag=='br':return '\u2028'
 return ''.join(text(c) for c in node.children)
def clean(value):return re.sub(r'[ \t\r\n\xa0]+',' ',value.replace('\xad','').replace('\u200b','').replace('\ufeff','')).replace('\u2028','\n').strip()
def date(body,year):
 m=re.match(r'^\(([А-Яа-яЁё]+)\.?\s*(\d{1,2})\.?\)\.?\s*',body)
 if m and m[1].lower() in MONTHS and 1<=int(m[2])<=31:return f'{int(m[2])} {MONTHS[m[1].lower()]}, {year}',body[m.end():].strip()
 return '',body

def parse(path):
 year=re.search(r'19\d{2}',path.name)[0];url='https://roerich-lib.ru/'+path.stem;bs=list(blocks(content(path.read_text())))
 starts=[i for i,b in enumerate(bs) if b.tag=='h2' and 'Грани' in clean(text(b)) and year in clean(text(b))];start=starts[-1];notes={}
 for b in bs:
  t=clean(text(b));m=re.match(r'^\[(\d+)\]\s*(.+)',t,re.S)
  if m:notes[m[1]]=t
 records=[];current=None;repairs=[]
 def finish():
  if current is None:return
  body='\n\n'.join(current.pop('parts')).strip();assert body,(path,current)
  current['date'],current['text']=date(body,year)
  refs=list(dict.fromkeys(re.findall(r'\[(\d+)\]',body)))
  attached=[notes[k] for k in refs if k in notes]
  if attached:current['text']+='\n\nПримечания\n\n'+'\n\n'.join(attached)
  records.append(current)
 for b in bs[start+1:]:
  t=clean(text(b))
  if not t:continue
  if re.match(r'^Конец\s+[Зз]аписей',t):break
  if b.tag!='p' or re.match(r'^\[\d+\]',t):continue
  m=re.match(r'^(\d{1,4})\s*(?:[.,)]\s*|\s+|(?=\())',t)
  strong=next(b.nodes('strong'),None);bold=strong is not None and re.match(r'^\s*\d',clean(text(strong))) is not None
  forced=next((num for (yr,phrase),num in FIXED_STARTS.items() if yr==year and t.startswith(phrase)),None)
  n=int(m[1]) if m else None
  # Plain numbered lists inside a record must remain part of that record.
  is_header=bool(m and (bold or (current is not None and n==int(re.match(r'\d+',str(current['number']))[0])+1 and re.match(r'^\d+[.,]',t))))
  if forced is not None:is_header=True;n=forced
  if is_header:
   finish();printed=n
   # Two obvious transcription errors have unambiguous adjacent numbering.
   if records and n!=int(re.match(r'\d+',str(records[-1]['number']))[0])+1 and ((year=='1962' and records[-1]['number']==557 and n==559) or (year=='1963' and records[-1]['number']==125 and n==226)):
    n=int(re.match(r'\d+',str(records[-1]['number']))[0])+1;repairs.append({'printed':printed,'number':n})
   body=t if forced is not None else t[m.end():]
   suffix=re.match(r'^[АA]\s*\.\s*',body)
   if suffix and bold:n=str(n)+'А';body=body[suffix.end():]
   current={'number':n,'title':str(n),'source':url,'parts':[body]}
   if forced is not None:repairs.append({'restoredNumber':n})
   if printed!=n:current['printedNumber']=printed
  elif current is not None:current['parts'].append(t)
 finish();return records,repairs

def main():
 catalog=json.loads((ROOT/'catalog.json').read_text());legacy_path=ROOT/'legacy-catalog.json'
 legacy=json.loads(legacy_path.read_text()) if legacy_path.exists() else [b for b in catalog if b['title'].startswith('Грани')]
 all_records={};report=[]
 for offset,year in enumerate(range(1951,1973)):
  year=str(year);records=[];repairs=[]
  for path in sorted(SOURCES.glob('*'+year+'*.html')):
   rows,fixes=parse(path);records.extend(rows);repairs.extend(fixes)
  assert records,(year,'No records')
  if year=='1961':
   for extra in json.loads(Path('/tmp/ay-grani-supplement.json').read_text()):
    body=re.sub(r'^1961\s*г\.\s*\d+\.\s*','',extra['text']);dt,body=date(body,year)
    records.append({'number':extra['number'],'title':str(extra['number']),'text':body,'date':dt,'source':extra['source'],'supplement':True})
   records.sort(key=lambda r:int(re.match(r'\d+',str(r['number']))[0]))
  nums=[r['number'] for r in records];base_nums=[int(re.match(r'\d+',str(n))[0]) for n in nums];dups=[n for n,c in collections.Counter(nums).items() if c>1];missing=sorted(set(range(1,max(base_nums)+1))-set(base_nums))
  all_records[year]=records;report.append({'year':year,'count':len(records),'lastNumber':max(base_nums),'missingNumbers':missing,'duplicateNumbers':dups,'repairs':repairs})
 Path(__file__).with_name('grani-import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False,indent=2))
 # Fail before replacing the catalog if any unexplained gap remains.
 if any(r['missingNumbers'] for r in report):
  Path('/tmp/ay-grani-parsed.json').write_text(json.dumps(all_records,ensure_ascii=False));return
 legacy_path.write_text(json.dumps(legacy,ensure_ascii=False));new=[]
 for offset,year in enumerate(range(1951,1973)):
  year=str(year);id=42+offset;records=all_records[year];seen=collections.Counter()
  for row in records:
   seen[row['number']]+=1;variant='' if seen[row['number']]==1 else '-'+str(seen[row['number']]);row['url']=f'/library/grani/{year}/{row["number"]}{variant}'
  (ROOT/'data'/f'{id}.json').write_text(json.dumps(records,ensure_ascii=False))
  new.append({'id':id,'title':'Грани Агни Йоги '+year,'url':'https://roerich-lib.ru/grany','count':len(records),'referenceSources':sorted(set(r['source'] for r in records)),'edition':'roerich-lib'})
 catalog=[b for b in catalog if not b['title'].startswith('Грани')];pos=next((i for i,b in enumerate(catalog) if b.get('group')=='additional'),len(catalog));catalog[pos:pos]=new
 (ROOT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False));print('Saved',sum(len(v) for v in all_records.values()),'records')
if __name__=='__main__':main()
