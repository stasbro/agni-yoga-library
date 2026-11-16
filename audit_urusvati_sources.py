# -*- coding: utf-8 -*-
"""Verify quotation/source correspondence; never publish a reference on proximity alone."""
import re,json,html
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
from import_library import Parser
from import_urusvati import text,normalize,body_html,classis
ROOT=Path(__file__).resolve().parent;CACHE=Path('/tmp/ay-urusvati-all')
def words(t):return [(m[0].lower().replace('ё','е'),m.start(),m.end()) for m in re.finditer(r'[а-яёa-z0-9]+',t.replace('[','').replace(']',''),re.I)]
def tokens(t):return re.findall(r'[а-яa-z0-9]+',t.lower().replace('ё','е').replace('[','').replace(']',''))
def matching(a,b):
 return [z for z in SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks() if z.size>=6]
def corpus():
 out={};paths=set(json.loads((CACHE/'manifest.json').read_text())['postFiles'].values())
 paths.update(str(p) for p in CACHE.glob('recovery-*.html'))
 for path in sorted(p for p in paths if p):
  root=Parser(Path(path).read_text()).root
  for node in root.nodes('div'):
   if not re.fullmatch(r'p\d+',node.attrs.get('id','')):continue
   pid=node.attrs['id'][1:]
   if pid in out:continue
   c=next((n for n in node.nodes('div') if classis(n,'content')),None)
   if c is None:continue
   t=normalize(text(c));first=t.split('\n')[0]
   if not re.search(r'Страниц|Разворот',first,re.I):continue
   out[pid]={'id':pid,'text':t,'path':path}
 return out
if __name__=='__main__':
 x=json.loads((ROOT/'dist/data/urusvati.json').read_text());c=corpus();(CACHE/'source-corpus.json').write_text(json.dumps(c,ensure_ascii=False));print('CORPUS',len(c),flush=True)
 index=defaultdict(set);ts={p:tokens(r['text']) for p,r in c.items()}
 for pid,t in ts.items():
  for i in range(len(t)-7):index[tuple(t[i:i+8])].add(pid)
 candidates=[]
 for row in x['cards']:
  a=tokens(row['text']);scores=defaultdict(int)
  for i in range(len(a)-7):
   for pid in index.get(tuple(a[i:i+8]),[]):scores[pid]+=1
  old=[]
  for pid in row['letters']:
   b=tokens(x['letters'][pid]['text']);blocks=matching(a,b);old.append({'id':pid,'longest':max((z.size for z in blocks),default=0),'matched':sum(z.size for z in blocks)})
  recovered=[]
  for pid,score in sorted(scores.items(),key=lambda t:-t[1]):
   if pid in row['letters']:continue
   blocks=matching(a,ts[pid]);recovered.append({'id':pid,'matched':sum(z.size for z in blocks),'longest':max((z.size for z in blocks),default=0)})
  candidates.append({'number':row['number'],'existing':old,'candidates':recovered[:12]})
 (CACHE/'source-matches.json').write_text(json.dumps(candidates,ensure_ascii=False,indent=2))
 for r in candidates:
  if any(a['longest']<8 for a in r['existing']) or not r['existing']:print(json.dumps(r,ensure_ascii=False))

def proof(quote,source):
 a,b=tokens(quote),tokens(source)
 blocks=[z for z in SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks() if z.size>=4]
 if not blocks:return None
 best=max(blocks,key=lambda z:z.size);phrase=' '.join(a[best.a:best.a+best.size]);count=sum(z.size for z in blocks)
 # A continuous quotation, a complete short quotation, or a densely matching variant.
 if not (best.size>=8 or best.size>=6 and len(phrase)>=40 or len(a)>=4 and count/len(a)>=.75):return None
 return {'quote':phrase,'words':best.size,'matchedWords':count,'excerptWords':len(a)}

def recover_record(pid,corpus):
 from import_urusvati_all import editorial
 raw=corpus[pid];root=Parser(Path(raw['path']).read_text()).root
 post=next(n for n in root.nodes('div') if n.attrs.get('id')=='p'+pid)
 c=next(n for n in post.nodes('div') if classis(n,'content'))
 t=normalize(text(c));t=re.split(r'Имя\s+(?:наборщика|редактора)\s*:',t,flags=re.I)[0].rstrip();first,_,rest=t.partition('\n')
 pages=re.search(r'Страниц[аы]?\s+(\d+)(?:\s*[-–]\s*(\d+))?',first,re.I)
 title=((pages[1]+'–'+pages[2]+' страницы') if pages[2] else 'Страница '+pages[1]) if pages else first.rstrip(' .')
 rest=re.sub(r'^\s*[-_─〰]{4,}\s*','',rest).strip()
 r={'id':pid,'title':title,'text':rest,'html':body_html(rest),'source':f'https://urusvati.group/viewtopic.php?p={pid}#p{pid}','images':[]}
 editorial(r)
 for img in post.nodes('img'):
  if not classis(img,'postimage'):continue
  m=re.search(r'[?&]id=(\d+)',img.attrs.get('src',''))
  if m:r['images'].append({'src':f'assets/urusvati/{m[1]}.jpg','alt':'Тетради Урусвати. '+title})
 return r

def apply_audit():
 path=ROOT/'dist/data/urusvati.json';x=json.loads(path.read_text());backup=CACHE/'before-source-audit.json'
 if not backup.exists():backup.write_text(json.dumps(x,ensure_ascii=False))
 c=json.loads((CACHE/'source-corpus.json').read_text());matches=json.loads((CACHE/'source-matches.json').read_text());changes=[];unresolved=[];verified=0;proofs=[]
 recovered={'87':['2535'],'100':['15153'],'320':['16012'],'323':['15911'],'343':['7911'],'359':['15080'],'394':['8772'],'407':['12570']}
 for row in x['cards']:
  row.setdefault('originalLetters',list(row['letters']));old=row['originalLetters'];pool=list(old)
  if row['number'] in recovered:
   for pid in recovered[row['number']]:
    if pid not in x['letters']:x['letters'][pid]=recover_record(pid,c)
    if pid not in pool:pool.append(pid)
  # Respect existing confirmed page boundaries; only ambiguous blocks split on actual blank lines.
  original=row.setdefault('originalSegments',row['segments']);segments=[]
  for segment in original:
   pieces=re.split(r'\n\s*\n',segment['text']) if segment.get('references') is not None else [segment['text']]
   for piece in pieces:
    if not piece.strip():continue
    refs=[];evidence={}
    # Recheck against the entire card source pool: existing split assignments may be wrong.
    for pid in pool:
     if pid not in x['letters']:continue
     p=proof(piece,x['letters'][pid]['text'])
     if p:refs.append(pid);evidence[pid]=p
    s={'letterId':refs[0] if len(refs)==1 else None,'references':refs,'text':piece.strip(),'html':body_html(piece.strip()),'sourceProof':evidence}
    segments.append(s);verified+=len(refs)
    for pid,p in evidence.items():proofs.append({'number':row['number'],'sourceId':pid,**p})
    if not refs:unresolved.append({'number':row['number'],'text':piece.strip(),'originalReferences':old})
  row['segments']=segments;row['letters']=list(dict.fromkeys(p for s in segments for p in s['references']))
  removed=[p for p in old if p not in row['letters']];added=[p for p in row['letters'] if p not in old]
  if removed or added:changes.append({'number':row['number'],'removed':removed,'added':added})
  assert re.sub(r'\s','',''.join(s['text'] for s in segments))==re.sub(r'\s','',row['text'])
 coverageWarnings=[]
 for row in x['cards']:
  for segment in row['segments']:
   a=tokens(segment['text']);covered=set()
   for pid in segment['references']:
    for block in SequenceMatcher(None,a,tokens(x['letters'][pid]['text']),autojunk=False).get_matching_blocks():
     if block.size>=3:covered.update(range(block.a,block.a+block.size))
   ratio=len(covered)/max(1,len(a))
   if ratio<.8:coverageWarnings.append({'number':row['number'],'coverage':round(ratio,2),'text':segment['text'][:220],'references':segment['references']})
 x['sourceAudit']={'date':'2026-11-11','verifiedLinks':verified,'changes':changes,'unresolved':unresolved,'coverageWarnings':coverageWarnings}
 path.write_text(json.dumps(x,ensure_ascii=False))
 (CACHE/'source-proof.json').write_text(json.dumps(proofs,ensure_ascii=False,indent=2))
 (ROOT/'URUSVATI_SOURCE_AUDIT_2026-11-11.json').write_text(json.dumps(x['sourceAudit'],ensure_ascii=False,indent=2))
 report=ROOT/'URUSVATI_REVIEW_2026-11-11.md';s=report.read_text().split('\n## Повторная проверка соответствия')[0]
 s=s.replace('Неоднозначная граница: текст оставлен единым блоком со всеми исходными ссылками; предположительное разделение не выполнялось.','Неоднозначная граница: см. повторную проверку ниже. Публикуются только ссылки с подтверждённым текстовым совпадением; исходные ссылки сохранены в данных для аудита.')
 s=s.replace('Импортирован весь раздел: **42 страницы форума, 415 отрывков, 554 полные записи, 556 сканов**.',f'Импортирован весь раздел: **42 страницы форума, 415 подборок**. После повторной проверки доступны **{len(x["letters"])} полных записей**; исходный импорт содержал 554 записи и 556 сканов.')
 s=s.replace('- В конце отображаемого отрывка добавляется `[...]`. В полные записи этот знак не добавляется.','- В конце отображаемого отрывка добавляется `[...]`. Перед началом с маленькой буквы также добавляется `[...]`, включая полные записи.')
 lines=['','## Повторная проверка соответствия отрывков источникам — 11 ноября 2026','',f'Проверены все 415 подборок. Для поиска источников дополнительно просмотрены тексты {len(c)} записей тетрадей из ранее загруженных страниц форума. Раздел [тетрадей](https://urusvati.group/viewforum.php?f=99) также проверен. Все {verified} опубликованных связей «отрывок — полная запись» подтверждены текстовым совпадением.','', 'Сверка игнорирует регистр, пунктуацию, ё/е и редакторские квадратные скобки. Основание — непрерывная цитата или высокая доля совпадения короткого отрывка; тематическая близость не считается подтверждением. У каждой опубликованной ссылки сохранена подтверждающая цитата в `sourceProof`. Это не утверждение о посимвольной идентичности редакций.','',f'На странице отображается пять подборок; числовая пагинация содержит 83 страницы. Старые адреса подборок сохранены. Неподтверждённых фрагментов без опубликованных ссылок: **{len(unresolved)}**.','', '### Изменённые ссылки','', '| Подборка | Скрыты неподтверждённые ссылки | Найдены подходящие источники |','|---|---|---|']
 for change in changes:
  n=change['number'];link=lambda p:f'[p{p}](https://urusvati.group/viewtopic.php?p={p}#p{p})'
  lines.append(f'| [{n}](http://localhost:8765/#worlds/157/{int(n)-1}) | '+(', '.join(map(link,change['removed'])) or '—')+' | '+(', '.join(map(link,change['added'])) or '—')+' |')
 lines+=['','### Подборка 21 — подтверждённый переход между страницами','','Первый абзац заканчивается на странице p1249 словами «Карма страны, страстно скоро после состоявшегося вам отъезда». Его начало находится в p1248. Поэтому обе ссылки сохранены под первым отрывком; после него добавлен `[...]`. Второй абзац соответствует p1251 и имеет собственную ссылку.','','### Начала с маленькой буквы','','Перед первым повествовательным фрагментом, начинающимся со строчной буквы, показывается буквальный `[...]`. Служебные строки с названием тетради, датами и разделителями пропускаются. Исходные тексты не переписываются. Правило действует и для p2135, даже после удаления ссылки на него из подборки 46.','','### Фрагменты, для которых источник ещё не подтверждён','']
 for r in unresolved:
  n=r['number'];quote=r['text'][:220].replace('\n',' ').replace('|','\\|');lines.append(f'- [Подборка {n}](http://localhost:8765/#worlds/157/{int(n)-1}): «{quote}…». Неподтверждённые ссылки не опубликованы.')
 if not unresolved:lines.append('Не осталось: у каждого отображаемого фрагмента есть подтверждённый источник.')
 lines+=['','### Неполное буквальное совпадение редакций','','У следующих фрагментов подтверждена цитата в указанной записи, но автоматическое покрытие трёхсловными последовательностями ниже 80%. Возможны различия расшифровки, сокращений или пропущенное продолжение. Тексты сохранены; совпавшая часть подтверждает ссылку, а полное соответствие всех слов не заявляется.','']
 for warning in coverageWarnings:
  n=warning['number'];quote=warning['text'].replace('\n',' ').replace('|','\\|')
  lines.append(f'- [Подборка {n}](http://localhost:8765/#worlds/157/{int(n)-1}), покрытие {round(warning["coverage"]*100)}%: «{quote}…». Источники: '+', '.join(f'[p{pid}](https://urusvati.group/viewtopic.php?p={pid}#p{pid})' for pid in warning['references'])+'.')
 lines+=['','Ранее перечисленные неоднозначности и повторы оставлены выше как история первичной проверки; актуальный статус ссылок указан в этом разделе. Исходные тексты и старые адреса полных записей не удалялись. Обновления пока локальные.','']
 report.write_text(s+'\n'.join(lines))
 print('AUDIT',verified,'links; changes',changes,'unresolved',len(unresolved),'letters',len(x['letters']))
if __name__=='__main__':apply_audit()
