"""Import forum 105 topic titles and only the first page of topic 157."""
from pathlib import Path
from urllib.parse import urljoin,parse_qs,urlparse
import re,json,html,urllib.request,concurrent.futures
from import_library import Parser,Node
from typography import typograph
ROOT=Path(__file__).resolve().parent/'dist'
def classis(n,name):return name in n.attrs.get('class','').split()
def text(n):
 if isinstance(n,str):return re.sub(r'[\r\n\t]+',' ',n)
 if n.tag=='br':return '\n'
 if n.tag in ['script','style']:return ''
 if n.tag=='a' and re.search(r'viewtopic\.php',n.attrs.get('href','')):return ''
 return ''.join(text(c) for c in n.children)+ ('\n' if n.tag in ['p','div','blockquote'] else '')
def normalize(t):
 t=re.sub(r'[ \t\r]+',' ',t);t=re.sub(r' *\n *','\n',t);t=re.sub(r'\n{3,}','\n\n',t).strip();return typograph(t)
def body_html(t):
 t=re.sub(r'(?m)^[ \t]*[-_─〰]{4,}[ \t]*$', '\n\n__RULE__\n\n', t)
 parts=re.split(r'\n\s*\n',t)
 return ''.join('<hr class="notebook-rule">' if p=='__RULE__' or re.fullmatch(r'[-_─〰\s]{4,}',p) else '<p>'+html.escape(p).replace('\n','<br>')+'</p>' for p in parts if p.strip())
def load(path):return Parser(Path(path).read_text()).root
def main():
 forum=load('/tmp/ay-forum-105.html');topics=[]
 for a in forum.nodes('a'):
  if classis(a,'topictitle'):
   tid=int(parse_qs(urlparse(a.attrs['href']).query)['t'][0]);topics.append({'id':tid,'title':typograph(a.text().strip()),'source':f'https://urusvati.group/viewtopic.php?t={tid}','local':tid==157})
 root=load('/tmp/ay-forum-157.html');cards=[];letters={};assets=[]
 for post in root.nodes('div'):
  if not re.fullmatch(r'p\d+',post.attrs.get('id','')):continue
  contents=next((n for n in post.nodes('div') if classis(n,'content')),None)
  if contents is None:continue
  links=[]
  for a in contents.nodes('a'):
   m=re.search(r'[?&]p=(\d+)',a.attrs.get('href',''))
   if m and m[1] not in links:links.append(m[1])
  t=normalize(text(contents));date=''
  m=re.match(r'^(?:\[(\d{4})\]|(\d{1,2})-([IVX]+)\.\[?(\d{4})\]?)\s*',t)
  if m:
   date=m[1]+' г.' if m[1] else f'{int(m[2])} '+{'VII':'июля','IX':'сентября'}[m[3]]+', '+m[4];t=t[m.end():].strip()
  card={'id':post.attrs['id'][1:],'number':str(len(cards)+1),'date':date,'text':t,'html':body_html(t),'letters':links,'source':'https://urusvati.group/viewtopic.php?p='+post.attrs['id'][1:]+'#'+post.attrs['id']}
  cards.append(card)
  for pid in links:
   if pid in letters:continue
   page=load('/tmp/ay-urusvati-posts/'+pid+'.html');fullpost=next(n for n in page.nodes('div') if n.attrs.get('id')=='p'+pid);content=next(n for n in fullpost.nodes('div') if classis(n,'content'));fulltext=normalize(text(content));fulltext=re.split(r'Имя\s+(?:наборщика|редактора)\s*:',fulltext,flags=re.I)[0].rstrip();first,_,rest=fulltext.partition('\n');pages=re.search(r'Страниц[аы]\s+(\d+)\s*[-–]\s*(\d+)',first)
   assert pages,(pid,first)
   title=f'{pages[1]}–{pages[2]} страницы';rest=re.sub(r'^\s*[-_─〰]{4,}\s*','',rest).strip()
   scans=[]
   for img in fullpost.nodes('img'):
    if not classis(img,'postimage'):continue
    attachment=parse_qs(urlparse(img.attrs['src']).query).get('id',[''])[0]
    if attachment:
     local='assets/urusvati/'+attachment+'.jpg';assets.append((f'https://urusvati.group/download/file.php?id={attachment}&mode=view',local));scans.append({'src':local,'alt':'Тетради Урусвати. '+title})
   letters[pid]={'id':pid,'title':title,'text':rest,'html':body_html(rest),'source':f'https://urusvati.group/viewtopic.php?p={pid}#p{pid}','images':scans}
 data={'title':'Миры земные и Тонкие','topic':'Международная политика','topicId':157,'sourcePage':1,'topics':topics,'cards':cards,'letters':letters}
 assert len(cards)==10 and len(letters)==13 and len(topics)==47
 from enrich_urusvati import enrich
 enrich(data)
 (ROOT/'data/urusvati.json').write_text(json.dumps(data,ensure_ascii=False))
 (ROOT/'assets/urusvati').mkdir(parents=True,exist_ok=True)
 def fetch(pair):
  url,local=pair;p=ROOT/local
  if not p.exists():p.write_bytes(urllib.request.urlopen(url,timeout=60).read())
  assert p.stat().st_size>1000
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(fetch,set(assets)))
 print(len(topics),'topics;',len(cards),'cards;',len(letters),'full letters;',len(set(assets)),'scans')
if __name__=='__main__':main()
