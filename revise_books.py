"""Preserve published row indices while restoring front matter and book structure."""
import json,re
from zipfile import ZipFile
from pathlib import Path
from import_library import Parser,Node,blocks,content,clean
ROOT=Path(__file__).resolve().parent/'dist'
ROMANS=[(1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]
def roman(n):
 out=''
 for value,label in ROMANS:
  count,n=divmod(n,value);out+=label*count
 return out

def sentence(t):
 t=re.sub(r'\s+',' ',t).strip();m=re.search(r'[.!?…](?:\s|$)',t);return t[:m.end()].strip() if m and m.end()<200 else t[:180].rstrip()+('…' if len(t)>180 else '')
def inline(n):
 if not isinstance(n,Node):return n
 if n.tag in ['script','style']:return ''
 if n.tag=='br':return '\u2028'
 return ''.join(inline(c) for c in n.children)
def prose(n):return clean(inline(n)).replace('\u2028','\n')
def titlecase(s):
 fixes={'Из Жизни Христа':'Из жизни Христа','Князь Мира Сего':'Князь мира сего','Золото и Тьма':'Золото и тьма','Основа Учения':'Основа учения'}
 return fixes.get(s,s[:1].upper()+s[1:])
BASELINE=ZipFile(Path(__file__).with_name('ay-full-grani-2026-11-09.zip'))
def load(id):return json.loads(BASELINE.read(f'ay/data/{id}.json'))
def write(id,rows):(ROOT/'data'/f'{id}.json').write_text(json.dumps(rows,ensure_ascii=False))
def preserve(catalog,legacy,id):
 old=next((b for b in catalog if b['id']==id),None)
 if old and not any(b['id']==id for b in legacy):legacy.append(old)

catalog=json.loads(BASELINE.read('ay/catalog.json'));legacy=json.loads((ROOT/'legacy-catalog.json').read_text())
# Buddhism: the book's title divides its foreword and first section.
old=load(40);preface,body=re.split(r'\n\nОСНОВЫ БУДДИЗМА\n\n',old[0]['text'],maxsplit=1)
rows=[{'title':'Предисловие','displayTitle':'Предисловие','navLabel':'Предисловие','url':'/library/buddhism/preface','text':preface,'section':True}]
for i,text in enumerate([body]+[r['text'] for r in old[1:]],1):
 rows.append({'title':'Основы буддизма' if i==1 else roman(i),'displayTitle':'Основы буддизма' if i==1 else '', 'roman':roman(i),'navLabel':roman(i),'url':f'/library/buddhism/{i}','text':text,'section':True})
for r in rows:r['tocTitle']=sentence(r['text'])
write(64,rows);preserve(catalog,legacy,40);buddha={**next(b for b in catalog if b['id']==40),'id':64,'title':'Основы буддизма','count':len(rows),'tocMode':'excerpt'}
# Cryptograms: one page per subsection, grouped under the source's eleven chapters.
s=Path('/tmp/ay-cryptograms-new.html').read_text();root=next(Parser(s).root.nodes('section'));bs=list(blocks(root));rows=[];pref=[];collect=False;group='';chapter=0;current=None
for b in bs:
 t=prose(b)
 if b.tag=='h3' and t=='От редакции':
  if current:rows.append(current);current=None
  break
 if t.lower().startswith('часто так называемые апокрифы'):collect=True
 if b.tag=='h2' and 'superChapter' in b.attrs.get('class',''):
  if current:rows.append(current);current=None
  if pref and not rows:rows.append({'title':'Предисловие','displayTitle':'Предисловие','navLabel':'Предисловие','url':'/library/cryptograms/preface','text':'\n\n'.join(pref),'section':True,'tocTitle':'Предисловие','tocTitleExact':True})
  collect=False;chapter+=1;group=titlecase(t);continue
 if b.tag=='h2' and chapter:
  anchor=next((a for a in b.nodes('a') if re.fullmatch(r'b\d+',a.attrs.get('id',''))),None)
  if anchor:
   if current:rows.append(current)
   index=int(anchor.attrs['id'][1:])+1;name=titlecase(t)
   current={'title':name,'displayTitle':name,'navLabel':roman(index),'roman':roman(index),'groupTitle':group,'chapterRoman':roman(chapter),'url':f'/library/cryptograms/{anchor.attrs["id"]}','text':'','section':True,'tocTitle':name,'tocTitleExact':True}
  elif current:rows.append(current);current=None
 elif b.tag=='p' and t:
  if current:current['text']+=('\n\n' if current['text'] else '')+t
  elif collect:pref.append(t)
 if b.tag.startswith('h') and chapter and 'Примечания' in t:
  if current:rows.append(current);current=None
  break
if current:rows.append(current)
assert len([r for r in rows if r.get('roman')])==67
assert all(r['text'] for r in rows)
write(65,rows);preserve(catalog,legacy,39);crypto={**next(b for b in catalog if b['id']==39),'id':65,'count':len(rows),'url':'https://agniyoga.org/ay_ru/On-Eastern-Crossroads.php','tocMode':'hierarchy'}
# Commune (Riga, 1936): preserve the two introductory texts separately.
url='https://roerich-lib.ru/zhivaya-etika/obshchina';bs=list(blocks(content(Path('/tmp/ay-obshchina-new.html').read_text())));start=max(i for i,b in enumerate(bs) if b.tag=='h2' and clean(b.text())=='ОБЩИНА');front=[[]];records=[];cur=None;notes={}
for b in bs:
 t=prose(b);m=re.match(r'^\[(\d+)\]\s*(.+)',t,re.S)
 if m:notes[m[1]]=t
for b in bs[start+1:]:
 if b.tag!='p':continue
 t=prose(b)
 if not t or re.match(r'^\[\d+\]',t):continue
 m=re.match(r'^(\d+)\.\s*',t)
 if m and int(m[1])==(cur['number']+1 if cur else 1):
  if cur:records.append(cur)
  cur={'number':int(m[1]),'title':m[1],'text':t[m.end():],'url':f'/library/commune-1936/{m[1]}','source':url}
 elif cur:
  if re.match(r'^(?:Текстологический комментарий|ПРИМЕЧАНИЯ|СОДЕРЖАНИЕ|Конец)',t):break
  cur['text']+='\n\n'+t
 else:
  if re.fullmatch(r'[ *·]+',t):
   if front[-1]:front.append([])
  else:front[-1].append(t)
# A source may separate the number and its body across blocks; validate before saving.
if cur:records.append(cur)
assert [r['number'] for r in records]==list(range(1,276)),[r['number'] for r in records][:10]
intros=[{'title':label,'navLabel':label,'displayTitle':'','intro':True,'section':True,'text':'\n\n'.join(text),'url':f'/library/commune-1936/intro-{i+1}','source':url} for i,(label,text) in enumerate(zip(['Introductio','Praefatio'],[f for f in front if f]))]
assert len(intros)==2
for r in intros+records:
 attached=[notes[k] for k in dict.fromkeys(re.findall(r'\[(\d+)\]',r['text'])) if k in notes]
 if attached:r['text']+='\n\nПримечания\n\n'+'\n\n'.join(attached)
write(66,intros+records);preserve(catalog,legacy,2);commune={**next(b for b in catalog if b['id']==2),'id':66,'title':'Община. 1936','count':len(intros+records),'url':url,'sourceFile':None}
replacements={2:commune,39:crypto,40:buddha};catalog=[replacements.get(b['id'],b) for b in catalog]
# Restore PDF front matter, appending extra pages physically to keep old hash indices valid.
audit=json.loads(Path('/tmp/ay-front-pages.json').read_text());groups={1:[[6],[7],[8]],4:[[6],[7]],5:[[6],[7,8]],7:[[6],[7]],8:[[6]],9:[[6]],10:[[6,7]],11:[[6]],12:[[6]],13:[[6]],14:[[6,7]]}
labels={4:['Introductio','Предисловие'],14:['Введение']}
for id,pagegroups in groups.items():
 rows=load(id);book=audit[str(id)];original=[r for r in rows if not r.get('intro') or r.get('source')=='pdf'];rows=original
 intro_index=next((i for i,r in enumerate(rows) if not r.get('number')),None);new=[]
 for j,pages in enumerate(pagegroups):
  pieces=[]
  for page in book['pages']:
   if page['page'] in pages:
    lines=[t for t in page['lines'] if t not in ['ПРЕДИСЛОВИЕ','ВВЕДЕНИЕ']];pieces.append('\n'.join(lines))
  text='\n'.join(pieces);text=re.sub(r'([А-Яа-яЁё])[-\u00ad]\n([а-яё])',r'\1\2',text);text=re.sub(r'\n',' ',text).strip();text=re.sub(r'\s+',' ',text)
  if id==1 and j==0:text='\n'.join(next(p for p in book['pages'] if p['page']==6)['lines'])
  title=labels.get(id,['Introductio','Praefatio','Prooemium'])[j];base=rows[intro_index] if j==0 and intro_index is not None else {}
  new.append({**base,'title':title,'navLabel':title,'displayTitle':title if title in ['Предисловие','Введение'] else '', 'text':text,'intro':True,'section':True,'source':'pdf','url':base.get('url',f'/pdf/{id}/intro-{j+1}'),'readingOrder':j})
 for i,r in enumerate(rows):r['readingOrder']=len(new)+i
 for j,r in enumerate(new):
  if j==0 and intro_index is not None:rows[intro_index]=r
  else:rows.append(r)
 write(id,rows)
 for b in catalog:
  if b['id']==id:b['count']=len(rows)
# The Call: the dedication and the dated opening are separate texts.
rows=load(0);old=rows[0];text=old['text'];parts=re.split(r'\n(?:Лондон\.?\s*)?Март 24, 1920\s*\n',text,maxsplit=1)
assert len(parts)==2
for i,r in enumerate(rows):r['readingOrder']=i+2
rows[0]={**old,'text':parts[0].strip(),'title':'Introductio','navLabel':'Introductio','displayTitle':'','intro':True,'section':True,'readingOrder':0}
rows.append({'text':parts[1].strip(),'title':'Praefatio','navLabel':'Praefatio','displayTitle':'','date':'Лондон. 24 марта, 1920','url':'/pdf/zov/intro-2','source':'pdf','intro':True,'section':True,'readingOrder':1})
write(0,rows)
for b in catalog:
 if b['id']==0:b['count']=len(rows)
(ROOT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False));(ROOT/'legacy-catalog.json').write_text(json.dumps(legacy,ensure_ascii=False))
print('Buddhism',buddha['count'],'Cryptograms',crypto['count'],'Commune',commune['count'])
