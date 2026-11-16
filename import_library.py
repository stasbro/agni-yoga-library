"""Import public-domain E. Roerich works; audit Grani numbering without copying texts."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
import urllib.request,json,re,concurrent.futures
ROOT=Path(__file__).resolve().parent/'dist'
class Node:
 def __init__(self,tag='',attrs=()):self.tag=tag;self.attrs=dict(attrs);self.children=[]
 def text(self):return ''.join(c.text() if isinstance(c,Node) else c for c in self.children)
 def nodes(self,tag=None):
  for c in self.children:
   if isinstance(c,Node):
    if tag is None or c.tag==tag:yield c
    yield from c.nodes(tag)
class Parser(HTMLParser):
 def __init__(self,s):super().__init__(convert_charrefs=True);self.root=Node();self.stack=[self.root];self.feed(s)
 def handle_starttag(self,t,a):
  n=Node(t,a);self.stack[-1].children.append(n)
  if t not in ['area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr']:self.stack.append(n)
 def handle_endtag(self,t):
  for i in range(len(self.stack)-1,0,-1):
   if self.stack[i].tag==t:self.stack=self.stack[:i];break
 def handle_data(self,s):self.stack[-1].children.append(s)
def get(url):return urllib.request.urlopen(url,timeout=45).read().decode()
def content(s):
 root=Parser(s).root
 candidates=[n for n in root.nodes('div') if set(['uk-panel','uk-margin']).issubset(n.attrs.get('class','').split())]
 return max(candidates,key=lambda n:len(n.text()))
def clean(s):return re.sub(r'[ \t\r\n\xa0]+',' ',s).strip()
def blocks(node):
 for c in node.children:
  if not isinstance(c,Node):continue
  if c.tag in ['p','h1','h2','h3','h4','hr']:yield c
  elif c.tag not in ['script','style','nav']:yield from blocks(c)
def row(i,title,text,book_id,url,number=None):
 r={'title':title,'text':text.strip(),'url':f'/library/{book_id}/{i}','source':url,'section':True}
 if number is not None:r['number']=number
 return r
def save(book_id,title,rows,url):
 assert rows and all(r['text'].strip() for r in rows)
 (ROOT/'data'/f'{book_id}.json').write_text(json.dumps(rows,ensure_ascii=False))
 return {'id':book_id,'title':title,'url':url,'count':len(rows),'group':'additional','pagination':'sections'}
def main():
 catalog=json.loads((ROOT/'catalog.json').read_text());new=[]
 url='https://roerich-lib.ru/e-i-rerikh/osnovy-buddizma';node=content(Path('/tmp/ay-buddhism.html').read_text());parts=[];current=[];started=False
 for b in blocks(node):
  t=clean(b.text())
  if b.tag.startswith('h') and t.lower()=='предисловие':started=True;continue
  if not started:continue
  if b.tag=='hr':
   if current:parts.append('\n\n'.join(current));current=[]
  elif t:current.append(t)
 if current:parts.append('\n\n'.join(current))
 rows=[row(i,'Предисловие' if i==0 else f'Раздел {i}',text,40,url) for i,text in enumerate(parts)]
 new.append(save(40,'Основы Буддизма',rows,url));print('Buddhism:',len(rows),flush=True)
 url='https://roerich-lib.ru/e-i-rerikh/naputstvie-vozhdyu';node=content(Path('/tmp/ay-leader.html').read_text());rows=[];current=[];num=None
 for b in blocks(node):
  t=clean(b.text());m=re.match(r'^(\d+)\.\s*(.*)',t,re.S)
  if m:
   if num is not None:rows.append(row(len(rows),str(num),'\n\n'.join(current),41,url,num))
   num=int(m[1]);current=[m[2]]
  elif num is not None and t:current.append(t)
 if num is not None:rows.append(row(len(rows),str(num),'\n\n'.join(current),41,url,num))
 assert [r['number'] for r in rows]==list(range(1,len(rows)+1))
 new.append(save(41,'Напутствие Вождю',rows,url));print('Leader:',len(rows),flush=True)
 # The ICR server denies automated access. Its identical 1929 edition is available here.
 url='https://roerich-lib.ru/index.php/kriptogrammy-vostoka';pages=[get(url),get(url+'?start=10')];links=[]
 for page in pages:
  for a in Parser(page).root.nodes('a'):
   t=clean(a.text());href=a.attrs.get('href','')
   if re.match(r'^\d+\.\s',t) or t.lower()=='предисловие':
    pair=(urljoin(url,href),t)
    if pair not in links and 'kriptogrammy' in href:links.append(pair)
 def read(pair):
  u,t=pair;n=content(get(u));texts=[clean(b.text()) for b in blocks(n) if b.tag=='p' and clean(b.text())]
  return u,t,'\n\n'.join(texts)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:raw=list(ex.map(read,links))
 rows=[row(i,t,text,39,u) for i,(u,t,text) in enumerate(raw)]
 assert len(rows)>=11
 new.insert(0,save(39,'Криптограммы Востока',rows,url));print('Cryptograms:',len(rows),flush=True)
 catalog=[b for b in catalog if b['id'] not in {39,40,41}];catalog.extend(new)
 (ROOT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False))
if __name__=='__main__':main()
