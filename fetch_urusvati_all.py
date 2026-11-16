"""Download topic pagination and only full posts referenced by that topic."""
from pathlib import Path
import sys,re,json,urllib.request,time,concurrent.futures
from import_library import Parser
CACHE=Path('/tmp/ay-urusvati-all');CACHE.mkdir(exist_ok=True)

def fetch(url,path):
 if path.exists() and path.stat().st_size>10000:return path
 for attempt in range(3):
  try:
   request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; LibraryContentImport/1.0)'})
   data=urllib.request.urlopen(request,timeout=50).read();assert b'postbody' in data
   path.write_bytes(data);return path
  except Exception:
   if attempt==2:raise
   time.sleep(1+attempt)

def posts(path):
 root=Parser(path.read_text()).root
 return [(n.attrs['id'][1:],n) for n in root.nodes('div') if re.fullmatch(r'p\d+',n.attrs.get('id',''))]
def main():
 first=fetch('https://urusvati.group/viewtopic.php?t=157',CACHE/'topic-0.html');raw=first.read_text()
 starts=[int(s) for s in re.findall(r'[?&](?:amp;)?start=(\d+)',raw)];last=max(starts)
 jobs=[(f'https://urusvati.group/viewtopic.php?t=157&start={s}',CACHE/f'topic-{s}.html') for s in range(0,last+1,10)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  for p in pool.map(lambda job:fetch(*job),jobs):print('Topic',p.stem,flush=True)
 refs=[];index={}
 for p in list(Path('/tmp/ay-urusvati-posts').glob('*.html'))+list(CACHE.glob('full-*.html')):
  for pid,node in posts(p):index[pid]=str(p)
 for _,p in jobs:
  for pid,node in posts(p):
   content=next((n for n in node.nodes('div') if n.attrs.get('class')=='content'),None)
   if not content:continue
   for a in content.nodes('a'):
    href=a.attrs.get('href','');m=re.search(r'(?:[?&]p=|#p)(\d+)',href)
    if m and m[1] not in refs:refs.append(m[1])
 missing=[pid for pid in refs if pid not in index];print('Referenced',len(refs),'missing',len(missing),flush=True)
 failures=[]
 while missing:
  batch=missing[:3]
  def get(pid):
   try:return pid,fetch('https://urusvati.group/viewtopic.php?p='+pid,CACHE/('full-'+pid+'.html')),None
   except Exception as e:return pid,None,str(e)
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(get,batch))
  for pid,p,error in results:
   if error:failures.append({'id':pid,'error':error});index[pid]=None;continue
   for found,node in posts(p):index[found]=str(p)
  missing=[pid for pid in refs if pid not in index]
  print('Full records remaining',len(missing),flush=True)
 (CACHE/'manifest.json').write_text(json.dumps({'pages':[str(p) for _,p in jobs],'refs':refs,'postFiles':index,'failures':failures},ensure_ascii=False))
 print('DONE',len(jobs),'pages',len(refs),'references',len(failures),'fetch failures',flush=True)
if __name__=='__main__':main()
