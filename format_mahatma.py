"""Normalize letter dates, remove duplicate receipt lines, and build TOC previews."""
import re,html,json
from pathlib import Path
MONTHS='января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря'
def plain(s):return html.unescape(re.sub('<[^>]+>','',s)).strip()
def dates(s):
 s=re.sub(r'\b(\d{1,2})(?:-го)?\s+('+MONTHS+r')\s*,?\s*(\d{2}|18\d{2})\s*г\.?',lambda m:f'{int(m[1])} {m[2]}, {"18"+m[3] if len(m[3])==2 else m[3]} г.',s,flags=re.I)
 return s

def format_rows(rows):
 removed=[]
 for row in rows:
  if not row.get('letter'):continue
  for key in ['title','text','html','date','correspondents']:row[key]=dates(row.get(key,''))
  # Repair date fragments in source headings that did not separate cleanly.
  for field in ['title']:
   t=row[field].replace('\xa0',' ')
   m=re.search(r'\b(\d{1,2})\.(\d{1,2})\.(18\d{2})',t)
   if m:
    months=MONTHS.split('|');row['date']=f'{int(m[1])} {months[int(m[2])-1]}, {m[3]}'
    row['correspondents']=re.sub(r'\s*\d{1,2}\.\d{1,2}\s*$','',row['correspondents']).rstrip(' .')
  if row['date']=='1881' and row['correspondents']=='– 1882':row['date']='1881–1882';row['correspondents']=''
  if 'августв' in row['date']:
   row['date']='22 августа, 1882';row['correspondents']=re.sub(r'\.\s*22$','',row['correspondents'])
  parts=re.findall(r'<p>(.*?)</p>',row['html'],re.S);clean=[]
  for i,p in enumerate(parts):
   lines=re.split(r'<br\s*/?>',p);keep=[]
   for line in lines:
    t=plain(line).replace('\xa0',' ')
    receipt=(i<3 and len(t)<240 and re.search(r'\bполучен[оыа]?\b',t,re.I))
    dateline=(i<2 and len(t)<130 and (re.match(r'^\d{1,2}\.\d{1,2}\.\d{2,4}',t) or re.search(r'\b\d{1,2}(?:-го)?\s+('+MONTHS+r')',t,re.I)) and not re.search(r'\b(?:(?:я|мой|мы|вы|однако)\b|(?:письм|написан|отвеч|сказ)\w*\b)',t,re.I))
    if receipt or dateline:
     if not row['date']:
      match=re.search(r'\b(\d{1,2})(?:-го)?\s+('+MONTHS+r')(?:,?\s*(18\d{2}))?',t,re.I)
      if match:row['date']=f'{int(match[1])} {match[2]}'+(', '+match[3] if match[3] else '')
     removed.append((row['number'],t));continue
    keep.append(line)
   if any(plain(x) for x in keep):clean.append('<p>'+'<br>'.join(keep)+'</p>')
  assert clean,row['number']
  row['html']=''.join(clean);row['text']='\n\n'.join(plain(p.replace('<br>','\n')) for p in clean)
  candidates=[plain(p) for p in clean]
  substantive=next((p for p in candidates if len(p)>100 and not p.startswith('(')),candidates[0])
  words=substantive.split();excerpt=' '.join(words[:14]).rstrip(' ,;:.!?')+('…' if len(words)>14 else '')
  row['tocTitle']=' · '.join(x for x in [row['correspondents'],row['date'],excerpt] if x);row['tocTitleExact']=True
 return removed
if __name__=='__main__':
 p=Path(__file__).resolve().parent/'dist/data/83.json';rows=json.loads(p.read_text());removed=format_rows(rows);p.write_text(json.dumps(rows,ensure_ascii=False));print('Removed duplicate receipt/date lines:',len(removed));Path('/tmp/ay-letter-lines-removed.json').write_text(json.dumps(removed,ensure_ascii=False,indent=2))
