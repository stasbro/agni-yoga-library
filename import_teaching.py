"""Import the main teaching text only, with safe semantic formatting and no notes."""
from pathlib import Path
import copy,html,json,re
from zipfile import ZipFile
from import_library import Node,content
from typography import typograph
ROOT=Path(__file__).resolve().parent/'dist';SOURCES=Path('/tmp/ay-teaching-sources')
SPECS=[('zov',67,0,'Зов. 1924',1,452,'zov'),('listy-sada-morii-kniga-vtoraya-ozarenie',68,1,'Озарение. 1925',1,362,'ozarenie'),('obshchina',69,66,'Община. 1936',1,275,''),('agni-joga',70,4,'Агни Йога. 1929',1,670,''),('bespredelnost-chast-i',71,5,'Беспредельность I. 1930',1,400,''),('bespredelnost-chast-ii',72,6,'Беспредельность II. 1930',401,918,''),('ierarkhiya',73,7,'Иерархия. 1931',1,460,''),('serdtse',74,8,'Сердце. 1932',1,600,''),('mir-ognennyj-ch-i',75,9,'Мир Огненный I. 1933',1,666,''),('mir-ognennyj-ch-ii',76,10,'Мир Огненный II. 1934',1,470,''),('mir-ognennyj-ch-iii',77,11,'Мир Огненный III. 1935',1,618,''),('aum',78,12,'Аум. 1936',1,600,''),('bratstvo',79,13,'Братство. 1937',1,610,''),('nadzemnoe',80,14,'Надземное I. 1938',1,955,'')]
REF=re.compile(r'\[\s*\d+(?:\s*[,–-]\s*\d+)*\s*\]')
MONTHS=dict(zip(['январь','февраль','март','апрель','май','июнь','июль','август','сентябрь','октябрь','ноябрь','декабрь'],['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря']))
def skip(n):
 if not isinstance(n,Node):return False
 attrs=' '.join(str(n.attrs.get(k,'')) for k in ['href','name','id','class','style']).lower()
 return n.tag in ['script','style','table'] or bool(re.search(r'(?:#?_edn|#?_ftn|footnote|endnote)',attrs)) or (n.tag=='sup' and re.fullmatch(r'\s*\[?\d+\]?\s*',n.text()))
def scrub(n):
 if not isinstance(n,Node):return REF.sub('',n).replace('\xad','')
 if skip(n):return Node()
 result=Node(n.tag,n.attrs.items());result.children=[scrub(c) for c in n.children];return result
def raw(n):
 if not isinstance(n,Node):return n
 if n.tag=='br':return '\n'
 return ''.join(raw(c) for c in n.children)
def plain(n):return re.sub(r'[ \t\r\xa0]+',' ',raw(n)).strip()
def safe(n):
 if not isinstance(n,Node):return html.escape(typograph(re.sub(r'[ \t\r\n]+',' ',n)),quote=False)
 if n.tag=='br':return '<br>'
 body=''.join(safe(c) for c in n.children)
 tag={'b':'strong','i':'em'}.get(n.tag,n.tag)
 if tag in ['strong','em','u','s'] and raw(n).strip():return f'<{tag}>{body}</{tag}>'
 return body

def remove_prefix(n,length):
 for i,c in enumerate(n.children):
  if length<=0:break
  if isinstance(c,str):cut=min(len(c),length);n.children[i]=c[cut:];length-=cut
  else:length=remove_prefix(c,length)
 return length

def blocks(n):
 for child in n.children:
  if not isinstance(child,Node) or skip(child):continue
  if child.tag in ['p','h1','h2','h3','h4','hr']:yield child
  else:yield from blocks(child)

def date_label(t):
 m=re.match(r'^(?:(Лондон\.|Нью[–—-]Йорк\.)\s*)?('+'|'.join(MONTHS)+r')\s+(\d{1,2})(?:,?\s*(\d{4}))?\.?$',t,re.I)
 if m:return ((m[1]+' ') if m[1] else '')+str(int(m[3]))+' '+MONTHS[m[2].lower()]+(', '+m[4] if m[4] else '')
 return None

def parse(spec):
 slug,id,oldid,title,first,last,kind=spec;url='https://roerich-lib.ru/zhivaya-etika/'+slug;source=content((SOURCES/(slug+'.html')).read_text());bs=list(blocks(source));online=next(i for i,b in enumerate(bs) if plain(b)=='ЧИТАТЬ ON-LINE');start=next(i for i in range(online+1,len(bs)) if bs[i].tag=='h2' and plain(bs[i]));records=[];fronts=[];front=[];front_title='';front_date='';cur=None;year='';pending_date='';part='';chapter='';seen=False;expected=first
 def finish_front():
  nonlocal front,front_title,front_date
  if front:fronts.append({'nodes':front,'heading':front_title,'date':front_date});front=[];front_title='';front_date=''
 def finish():
  nonlocal cur
  if cur is not None:records.append(cur);cur=None
 for original in bs[start+1:]:
  original_text=plain(original)
  if original.tag in ['h1','h2','h3','h4'] and re.match(r'^(?:комментарий|текстологический комментарий|таблиц|словар|приложени|дополнительный комментарий)',original_text,re.I):break
  node=scrub(original);t=plain(node)
  if not t:continue
  if original.tag in ['h2','h3']:
   if kind=='ozarenie' and t.startswith('ЧАСТЬ '):
    finish();finish_front();part={'ЧАСТЬ ПЕРВАЯ':'I','ЧАСТЬ ВТОРАЯ':'II','ЧАСТЬ ТРЕТЬЯ':'III'}[t];chapter='';expected=1
   elif kind=='ozarenie' and re.fullmatch('[IVX]+',t):finish();chapter=t;expected=1
   elif t.upper() in ['ПРЕДИСЛОВИЕ','ВВЕДЕНИЕ']:finish_front();front_title=t.capitalize()
   elif kind=='zov' and re.fullmatch(r'19\d{2}',t):year=t
   continue
  if node.tag=='hr' or re.fullmatch(r'[_*—– -]+',t):
   if not seen:finish_front()
   continue
  if node.tag!='p':continue
  if not seen and t.upper() in ['ПРЕДИСЛОВИЕ','ВВЕДЕНИЕ']:
   finish_front();front_title=t.capitalize();continue
  if not seen and slug=='ierarkhiya' and t.startswith('Как претворить горчайшее') and front:finish_front()
  if not seen and re.fullmatch(r'\(?часть\s+(?:первая|вторая|третья)\)?',t,re.I):continue
  dt=date_label(t)
  if dt:
   if not seen:finish_front();front_date=dt
   else:finish();pending_date=dt
   m=re.search(r'19\d{2}',dt)
   if m:year=m[0]
   continue
  if kind=='ozarenie' and not seen and t.startswith('Спросят:') and front and plain(front[0]).startswith('Привет'):finish_front()
  header=re.match(r'^\s*(\d{1,4})\s*(?:[.,)]\s*|\s+|$)',raw(node))
  n=int(header[1]) if header else None
  if header and n==expected:
   finish();finish_front();seen=True;expected+=1;remove_prefix(node,header.end());cur={'number':n,'title':str(n),'nodes':[node],'date':pending_date,'source':url};pending_date=''
   if kind=='ozarenie':cur.update(part=part,chapter=chapter,coordinate=f'{part}.{chapter}.{n}',groupTitle='Часть '+{'I':'первая','II':'вторая','III':'третья'}[part],chapterTitle=chapter)
   if kind=='zov' and year:cur['groupTitle']=year+' год'
  elif not seen:front.append(node)
  elif cur is not None:cur['nodes'].append(node)
 finish();finish_front()
 def materialize(row):
  nodes=row.pop('nodes');paragraphs=[];text=[]
  for node in nodes:
   value=typograph(plain(node))
   if not value:continue
   text.append(value);cls=' class="verse"' if 'nul' in node.attrs.get('class','').split() else ''
   paragraphs.append(f'<p{cls}>'+safe(node).strip()+'</p>')
  row['text']='\n\n'.join(text);row['html']=''.join(paragraphs);assert row['text']
  return row
 result=[]
 for i,front in enumerate(fronts):
  heading=front.pop('heading');row=materialize(front);latin='Prooemium I' if i==0 else ['I','II','III'][i] if i<3 else str(i+1)
  if slug=='agni-joga' and i==0:latin='Prooemium'
  row.update(title=heading or latin,displayTitle=heading or latin,navLabel=heading or latin,intro=True,section=True,source=url,url=f'/teaching/{slug}/intro-{i+1}')
  result.append(row)
 for i,row in enumerate(records):
  row=materialize(row);key=row.get('coordinate',str(row['number']));row['url']=f'/teaching/{slug}/{key}';result.append(row)
 return result

def main():
 catalog=json.loads(ZipFile(Path(__file__).with_name('ay-books-typography-2026-11-09.zip')).read('ay/catalog.json'));legacy=json.loads((ROOT/'legacy-catalog.json').read_text());new={};report=[];staged={}
 for spec in SPECS:
  slug,id,oldid,title,first,last,kind=spec;rows=parse(spec);numbers=[r['number'] for r in rows if r.get('number')];report.append({'book':title,'count':len(rows),'introductions':[r['title'] for r in rows if r.get('intro')],'numbers':len(numbers),'first':min(numbers),'last':max(numbers)})
  if kind!='ozarenie':assert numbers==list(range(first,last+1)),(slug,len(numbers),next((n for n in range(first,last+1) if n not in numbers),None))
  else:assert len(numbers)==358,(slug,len(numbers))
  old=next(b for b in catalog if b['id']==oldid)
  if not any(b['id']==oldid for b in legacy):legacy.append(old)
  if slug=='nadzemnoe':
   ranges=[(80,14,1,289,'Надземное I. 1938'),(81,37,290,589,'Надземное II. 1939'),(82,38,590,955,'Надземное III. 1940')]
   for newid,prev,a,b,label in ranges:
    selected=[r for r in rows if (r.get('intro') and newid==80) or a<=r.get('number',-1)<=b];staged[newid]=selected
    new[prev]={'id':newid,'title':label,'url':spec[0],'sourceUrl':'https://roerich-lib.ru/zhivaya-etika/'+slug,'count':len(selected),'kind':'teaching','edition':'roerich-lib-teaching'}
    if not any(b['id']==prev for b in legacy):legacy.append(next(b for b in catalog if b['id']==prev))
  else:
   staged[id]=rows;new[oldid]={'id':id,'title':title,'url':'https://roerich-lib.ru/zhivaya-etika/'+slug,'count':len(rows),'kind':kind or 'teaching','edition':'roerich-lib-teaching'}
   if kind=='ozarenie':new[oldid]['tocMode']='ozarenie'
   if kind=='zov':new[oldid]['tocMode']='hierarchy'
 Path(__file__).with_name('teaching-import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 for id,rows in staged.items():(ROOT/'data'/f'{id}.json').write_text(json.dumps(rows,ensure_ascii=False))
 (ROOT/'catalog.json').write_text(json.dumps([new.get(b['id'],b) for b in catalog],ensure_ascii=False));(ROOT/'legacy-catalog.json').write_text(json.dumps(legacy,ensure_ascii=False))
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
