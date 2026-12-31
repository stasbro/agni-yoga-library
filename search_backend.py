"""Full-text search over all locally stored editions."""
import json,re,functools
from morphology import stem,match_score
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'dist'
def normalized(s):return re.sub(r'\s+',' ',s).lower().replace('ё','е').strip()
def snippet(text,terms):
 text=re.sub(r'\s+',' ',text).strip();positions=[normalized(text).find(t) for t in terms];positions=[p for p in positions if p>=0];start=max(0,min(positions,default=0)-80)
 if start:start=text.rfind(' ',0,start)+1
 return ('…' if start else '')+text[start:start+340]+('…' if len(text)>start+340 else '')
def corpus_revision():
 catalog_path=ROOT/'catalog.json';catalog=json.loads(catalog_path.read_text());paths=[catalog_path]+[ROOT/'data'/f"{book['id']}.json" for book in catalog]
 if (ROOT/'data/urusvati.json').exists():paths.append(ROOT/'data/urusvati.json')
 return tuple((str(path),path.stat().st_mtime_ns,path.stat().st_size) for path in paths)
def books():return load_books(corpus_revision())
@functools.lru_cache(maxsize=1)
def load_books(revision):
 catalog=json.loads((ROOT/'catalog.json').read_text())
 result=[(b,json.loads((ROOT/'data'/f"{b['id']}.json").read_text())) for b in catalog]
 source=ROOT/'data/urusvati.json'
 if source.exists():
  data=json.loads(source.read_text());rows=[]
  for i,r in enumerate(data['cards']):rows.append({**r,'title':'Международная политика · '+str(r['number']),'section':True,'number':None,'hash':f'#worlds/157/{i}'})
  for pid,r in data['letters'].items():rows.append({**r,'section':True,'hash':f'#notebook/{pid}'})
  result.append(({'id':'urusvati','title':'Тетради Урусвати. Миры земные и Тонкие'},rows))
 return result
books.cache_clear=load_books.cache_clear
@functools.lru_cache(maxsize=32)
def find_all(query,scope="all",revision=None):
 terms=re.findall(r'[\w]+',normalized(query),re.U)
 if not terms:return []
 matches=[]
 for book,rows in books():
  if scope=="notebooks" and not (book.get("kind")=="archive-notebook" or book.get("group")=="archive" or book["id"]=="urusvati"):continue
  if scope=="grani" and not book["title"].startswith("Грани"):continue
  if scope=="teaching" and (book.get("group") in ("additional","mahatma","archive") or book["title"].startswith("Грани") or book["id"]=="urusvati"):continue
  for i,row in enumerate(rows):
   if row.get('omitFromReader'):continue
   score=match_score(row.get('text',''),query) if row.get('text') else 0
   if score:
    matches.append({'book':book['title'],'number':row.get('coordinate',row.get('number') or row.get('roman',row['title'])),'date':row.get('date',''),'letter':bool(row.get('letter')),'section':bool(row.get('section') and not row.get('number')),'hash':row.get('hash',f"#read/{book['id']}/{i}"),'score':score,'snippet':snippet(row['text'],[stem(t) for t in terms])})
 return sorted(matches,key=lambda r:-r["score"])

def search(query,page,scope="all"):
 query=query.strip()[:150]
 if len(query)<2:return {'total':0,'page':1,'pages':0,'results':[]}
 results=find_all(query,scope if scope in ("all","teaching","grani","notebooks") else "all",corpus_revision());pages=(len(results)+9)//10;page=max(1,min(page,max(pages,1)))
 return {'total':len(results),'page':page,'pages':pages,'results':results[(page-1)*10:page*10]}
