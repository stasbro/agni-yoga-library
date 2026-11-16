"""Import the complete politics topic, preserve source references, and audit exceptions."""
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
import json,re,hashlib,html
from import_library import Parser
from import_urusvati import text,normalize,body_html,classis
from enrich_urusvati import split_collection,words
ROOT=Path(__file__).resolve().parent/'dist';CACHE=Path('/tmp/ay-urusvati-all')
issues=[]
def issue(kind,row,message,**extra):
 issues.append({'type':kind,'postId':row.get('id'),'local':('#worlds/157/'+str(int(row['number'])-1)) if row.get('number') else '#notebook/'+str(row['id']),'source':row.get('source'),'message':message,**extra})
def plain(t):return re.sub(r'\s+',' ',t).lower().replace('ё','е').strip()
def term_pattern(label):
 label=re.sub(r'\([^)]*\)','',label).strip();first=re.search(r'[А-Яа-яЁёA-Za-z]{3,}',label)
 if not first:return None
 term=first[0]
 if term.lower()=='формоза':return '(?:Формоз|Фирмоз)[а-яё]*'
 stem=term[:-2] if len(term)>6 else term[:-1] if len(term)>4 else term
 letters=r'[\[\]]*'.join(re.escape(c) for c in stem)
 return r'(?<![А-Яа-яЁёA-Za-z])'+(r'(?:супер)?' if term.lower().startswith('такс') else '')+letters+r'[А-Яа-яЁёA-Za-z\[\]]*'
def editorial(row):
 raw=row['text'];marker=re.search(r'(?:^|\n)\s*Примечани[ея](?:\s+(?:редактора|автора))?\s*[:.]?\s*\n',raw,re.I)
 row.setdefault('notes',[])
 if marker:
  main=raw[:marker.start()].rstrip();tail=raw[marker.end():].strip();tail=re.sub(r'\n\s*[-_─〰]{4,}\s*$','',tail).strip()
  pieces=re.split(r'(?m)^\s*(\*+|\d+[.)])\s*',tail);entries=[]
  if pieces[0].strip():entries.append(('',pieces[0].strip()))
  entries.extend((pieces[i],pieces[i+1].strip()) for i in range(1,len(pieces)-1,2) if pieces[i+1].strip())
  chunks=[chunk for marker,chunk in entries]
  markers=defaultdict(list)
  for ref in re.finditer(r'([А-Яа-яЁёA-Za-z][А-Яа-яЁёA-Za-z0-9\[\].-]*)(\*+)',main):markers[ref[2]].append(ref[1])
  for i,chunk in enumerate(chunks):
   # Keep all explanatory prose; external URLs are source metadata, not UI links.
   clean=re.sub(r'https?://\S+','',chunk);clean=re.sub(r'\s*См\.\s*$','',clean).strip()
   match=re.match(r'^(.{1,180}?)\s+[−—–-]\s+(.+)$',clean,re.S)
   label=match[1].strip() if match else 'Примечание';body=match[2].strip() if match else clean
   if not body:continue
   note={'id':f'{row["id"]}-{i+1}','label':label,'text':body,'source':row['source']}
   pattern=term_pattern(label)
   if label.startswith(('См.','Имеется','Примечание','В первич','В оригинал')):
    pattern=None;note['label']='Примечание';note['text']=clean
   marker=entries[i][0]
   if not pattern or not re.search(pattern,main,re.I):
    terms=list(dict.fromkeys(markers.get(marker,[])))
    if len(terms)==1 and sum(m==marker for m,_ in entries)==1:
     pattern=re.escape(terms[0]).replace('\\-','-')
     if label.startswith(('Имеется','См.','Примечание')):note['label']=terms[0];note['text']=clean
   if pattern:note['pattern']=pattern
   row['notes'].append(note)
   if not pattern or not re.search(pattern,main,re.I):issue('note_anchor',row,'Не удалось уверенно привязать примечание к первому упоминанию. Оно сохранено отдельной кнопкой.',note=label)
  if not row['notes'] and tail:row['notes']=[{'id':row['id']+'-notes','label':'Примечание','text':tail,'source':row['source']}];issue('note_format',row,'Нестандартное примечание сохранено целиком.')
  raw=main
 raw=re.sub(r'(?<=[А-Яа-яЁё\]])\*+','',raw);raw=re.sub(r'\n\s*[-_─〰]{4,}\s*$','',raw).strip()
 row['text']=raw;row['html']=body_html(raw)
 if re.search(r'(?:\w|\])\*',raw):issue('unresolved_footnote',row,'Есть звёздочка, которую не удалось связать с примечанием.')

def parse_date(t):
 months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];romans=['I','II','III','IV','V','VI','VII','VIII','IX','X','XI','XII']
 m=re.match(r'^\[?(19\d{2})\]?(?:\s*г\.?)?(?:\s*\n|\s*$)',t)
 if m:return m[1]+' г.',t[m.end():].strip()
 m=re.match(r'^(\d{1,2})\s*[-./]\s*([IVX]+|\d{1,2})\s*[-./]\s*\[?(19\d{2})\]?\.?\s*',t)
 if m:
  month=romans.index(m[2])+1 if m[2] in romans else int(m[2]) if m[2].isdigit() else 0
  if 1<=month<=12:return f'{int(m[1])} {months[month-1]}, {m[3]}',t[m.end():].strip()
 return '',t

def main():
 manifest=json.loads((CACHE/'manifest.json').read_text());node_cache={}
 def root(path):
  if path not in node_cache:node_cache[path]=Parser(Path(path).read_text()).root
  return node_cache[path]
 def post(pid):
  path=manifest['postFiles'].get(str(pid))
  if not path:return None
  return next((n for n in root(path).nodes('div') if n.attrs.get('id')=='p'+str(pid)),None)
 old=json.loads((ROOT/'data/urusvati.json').read_text());cards=[];letters={};assets={};seen=set()
 for page_no,path in enumerate(manifest['pages'],1):
  for node in root(path).nodes('div'):
   if not re.fullmatch(r'p\d+',node.attrs.get('id','')):continue
   pid=node.attrs['id'][1:]
   if pid in seen:continue
   seen.add(pid);c=next((n for n in node.nodes('div') if classis(n,'content')),None)
   if c is None:continue
   refs=[]
   for a in c.nodes('a'):
    m=re.search(r'(?:[?&]p=|#p)(\d+)',a.attrs.get('href',''))
    if m and m[1] not in refs:refs.append(m[1])
   date,t=parse_date(normalize(text(c)))
   row={'id':pid,'number':str(len(cards)+1),'date':date,'text':t,'html':body_html(t),'letters':refs,'source':f'https://urusvati.group/viewtopic.php?p={pid}#p{pid}','forumPage':page_no}
   editorial(row);cards.append(row)
   if not refs:issue('no_source',row,'В сообщении нет ссылки на полную запись. Отрывок сохранён, ссылка не придумана.')
   for ref in refs:
    if ref in letters:continue
    fullpost=post(ref)
    if fullpost is None:issue('missing_source',row,'Полная запись по ссылке недоступна.',reference=ref);continue
    content=next((n for n in fullpost.nodes('div') if classis(n,'content')),None)
    if content is None:issue('missing_source',row,'В полной записи не найден текст.',reference=ref);continue
    fulltext=normalize(text(content));fulltext=re.split(r'Имя\s+(?:наборщика|редактора)\s*:',fulltext,flags=re.I)[0].rstrip();first,_,rest=fulltext.partition('\n');pages=re.search(r'Страниц[аы]?\s+(\d+)(?:\s*[-–]\s*(\d+))?',first,re.I)
    if pages:title=(pages[1]+'–'+pages[2]+' страницы') if pages[2] else 'Страница '+pages[1];rest=re.sub(r'^\s*[-_─〰]{4,}\s*','',rest).strip()
    elif re.match(r'Разворот\s+\d+',first,re.I):title=first.rstrip(' .');rest=re.sub(r'^\s*[-_─〰]{4,}\s*','',rest).strip()
    else:
     heading=next((n.text().strip() for n in fullpost.nodes('h3')),'Запись '+ref);title=heading if len(heading)<150 else 'Запись '+ref;rest=fulltext
    full={'id':ref,'title':title,'text':rest,'html':body_html(rest),'source':f'https://urusvati.group/viewtopic.php?p={ref}#p{ref}','images':[]}
    if not pages and not re.match(r'Разворот\s+\d+',first,re.I):issue('source_header',full,'Нестандартный заголовок исходной записи: '+first[:160])
    editorial(full)
    for img in fullpost.nodes('img'):
     if not classis(img,'postimage'):continue
     src=img.attrs.get('src','');m=re.search(r'[?&]id=(\d+)',src)
     if m:
      fileid=m[1];local=f'assets/urusvati/{fileid}.jpg';assets[fileid]={'id':fileid,'url':f'https://urusvati.group/download/file.php?id={fileid}&mode=view','local':local};full['images'].append({'src':local,'alt':'Тетради Урусвати. '+title})
     else:issue('external_image',full,'Изображение не является вложением форума; адрес сохранён в сводке.',image=src)
    if not full['images']:issue('no_scan',full,'У полной записи нет доступного вложения со сканом.')
    letters[ref]=full
 # Split every source-linked collection; do not invent ambiguous boundaries.
 for row in cards:
  available=[pid for pid in row['letters'] if pid in letters]
  row['notes']=list({n['id']:n for n in row['notes']+[n for pid in available for n in letters[pid].get('notes',[]) if n.get('pattern') and re.search(n['pattern'],row['text'],re.I)]}.values())
  try:
   assert len(available)==len(row['letters']) and available
   boundary_letters={}
   for pid in row['letters']:
    content=letters[pid]['text'];content=re.sub(r'^(?:Тетрад[^\n]*|19\d{2}\s*г\.[^\n]*|\[Страница[^\n]*)(?:\n\s*)+','',content,flags=re.I);content=re.sub(r'^\[начало[^\]]*\]\s*','',content,flags=re.I)
    boundary_letters[pid]={**letters[pid],'text':content}
   row['segments']=split_collection(row,boundary_letters)
  except (AssertionError,IndexError,KeyError) as e:
   row['segments']=[{'letterId':available[0] if len(available)==1 else None,'text':row['text'],'html':row['html'],'references':available}]
   if len(available)>1:issue('ambiguous_split',row,'Границы отрывков по исходным страницам неоднозначны; весь текст сохранён вместе со всеми ссылками, без выдуманного разделения.',references=available)
  for note in row['notes']:
   pattern=note.get('pattern')
   if not pattern or not re.search(pattern,row['text'],re.I):issue('note_anchor',row,'Примечание не имеет уверенной привязки в отрывке; доступно отдельной кнопкой.',note=note['label'])
 # Detect exact duplicates, near duplicates, and repeated source references without deleting content.
 groups=defaultdict(list);repeats=defaultdict(list)
 for r in cards:
  groups[plain(r['text'])].append(r)
  for pid in r['letters']:repeats[pid].append(r)
 for group in groups.values():
  if len(group)>1:
   for r in group:issue('duplicate_text',r,'Полный дубль текста отрывка.',related=[{'local':'#worlds/157/'+str(int(other['number'])-1),'source':other['source']} for other in group if other is not r])
 for pid,group in repeats.items():
  if len(group)>1:issue('repeated_source',group[0],'Одна исходная запись использована в нескольких подборках. Это может быть нормальной тематической выборкой.',reference=pid,related=[{'local':'#worlds/157/'+str(int(r['number'])-1),'source':r['source']} for r in group])
 for i,a in enumerate(cards):
  ta=plain(a['text'])
  for b in cards[i+1:]:
   tb=plain(b['text'])
   if ta==tb or min(len(ta),len(tb))<80:continue
   ratio=min(len(ta),len(tb))/max(len(ta),len(tb))
   if ta in tb or tb in ta:score=1
   elif ratio>.8 and (set(a['letters'])&set(b['letters']) or len(set(ta.split())&set(tb.split()))/max(1,min(len(set(ta.split())),len(set(tb.split()))))>.8):score=SequenceMatcher(None,ta,tb,autojunk=False).ratio()
   else:continue
   if score>.88:issue('near_duplicate',a,'Вероятный повтор или расширенная версия отрывка; не удалено автоматически.',related=[{'local':'#worlds/157/'+str(int(b['number'])-1),'source':b['source']}])
 for row in cards+list(letters.values()):
  gaps=re.findall(r'\[[^\]]*(?:неразбор|ст[её]рт|утрачен|пропуск)[^\]]*\]',row['text'],re.I)
  if gaps:issue('manuscript_gap',row,'В источнике есть утрата или неразборчивый фрагмент рукописи. Обозначения сохранены, текст не восстановлен предположительно.',fragments=list(dict.fromkeys(gaps)))
 data={**old,'sourcePage':None,'sourcePages':len(manifest['pages']),'cards':cards,'letters':letters}
 (CACHE/'candidate.json').write_text(json.dumps(data,ensure_ascii=False));(CACHE/'assets.json').write_text(json.dumps(list(assets.values()),ensure_ascii=False));(CACHE/'issues.json').write_text(json.dumps(issues,ensure_ascii=False,indent=2))
 from collections import Counter
 print('CANDIDATE',len(cards),'cards',len(letters),'full records',len(assets),'scans');print('ISSUES',dict(Counter(i['type'] for i in issues)))
if __name__=='__main__':main()
