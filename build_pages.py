"""Build crawlable public HTML and compact routing/search manifests. No account data."""
import json,re,html,hashlib
from safe_markup import safe_reading_html
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parent;DIST=ROOT/'dist';BASE='https://dalekozashli.ru/ay/';VERSION='20261117-5'
SLUGS={67:'zov',68:'ozarenie',69:'obshchina',70:'agni-yoga',71:'bespredelnost-1',72:'bespredelnost-2',73:'ierarkhiya',74:'serdtse',75:'mir-ognennyi-1',76:'mir-ognennyi-2',77:'mir-ognennyi-3',78:'aum',79:'bratstvo',80:'nadzemnoe-1',81:'nadzemnoe-2',82:'nadzemnoe-3',84:'tetrad-278',85:'tetrad-327',83:'pisma-makhatm',65:'kriptogrammy-vostoka',64:'osnovy-buddizma',41:'naputstvie-vozhdyu'}
def dump(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')))
def esc(v):return html.escape(str(v),quote=True)
def text_html(text):return ''.join('<p>'+esc(p).replace('\n','<br>')+'</p>' for p in re.split(r'\n\s*\n',text or '') if p.strip())
def label(row,i):return str(row.get('coordinate') or row.get('number') or row.get('roman') or row.get('navLabel') or row.get('displayTitle') or row.get('title') or i+1)
def slug(row,i):
 if row.get('number') or row.get('coordinate'):return re.sub('[^a-z0-9-]+','-',str(row.get('coordinate') or row['number']).lower()).strip('-') or str(i+1)
 return 'intro-'+str(i+1)
def archive_card(book,reading=True):
 a=book['archive']
 if a['archiveNumber']=='327':return archive_card_327(book,reading)
 date='1929–1930; 1934 · датировка по имени исходного файла' if a['archiveNumber']=='327' else a['date'].replace(' - ',' — ')
 read=f'<a href="books/{SLUGS[book["id"]]}/intro-{book.get("startIndex",0)+1}/">Читать</a>' if reading else ''
 editorial='<div class="archive-editorial">'+''.join('<p>'+esc(text).replace('– А.В.','<em>– А.В.</em>')+'</p>' for text in a['editorial'])+'</div>' if a.get('editorial') else ''
 return f'<article class="archive-notebook-card" data-notebook="{esc(a["archiveNumber"])}"><h3>Тетрадь № {esc(a["archiveNumber"])}</h3><p class="archive-date">{esc(date)}</p><div class="archive-tags"><span>Московский корпус</span><span>Рукопись</span><span>{a["spreads"]} разворотов</span></div><p>{esc(a["description"])}</p><p>Номер Урусвати: {esc(a["forumNumber"])} · Музейный PDF: {esc(a["museumFile"])}</p><p class="archive-credit">{esc(a["transcription"])}. Редакция: {esc(a["editor"])}, {esc(a["edition"])}.</p>{editorial}<div class="archive-links">{read}<a href="{esc(a["docx"])}" download>DOCX</a><a href="{esc(a["pdf"])}" target="_blank" rel="noopener noreferrer">Оригинал PDF</a></div></article>'
def archive_card_327(book,reading=True):
 a=book['archive'];title=f'<a href="books/tetrad-327/intro-3/" aria-label="Читать тетрадь № 327">Тетрадь № 327</a>' if reading else 'Тетрадь № 327'
 editorial=''.join('<p>'+esc(text).replace('– А.В.','<em>– А.В.</em>')+'</p>' for text in a.get('editorial',[]))
 return f'<article class="archive-notebook-card" data-notebook="327"><h3>{title}</h3><p class="archive-date">1929–1930; 1934 · датировка по имени исходного файла</p><div class="archive-tags"><span>Московский корпус</span><span>Рукопись</span><span>{a["spreads"]} разворотов</span></div><p>{esc(a["description"])}</p><hr class="archive-description-divider"><div class="archive-editorial">{editorial}</div><p class="archive-credit">{esc(a["transcription"])}. Редакция: {esc(a["editor"])}, {esc(a["edition"])}.</p><div class="archive-links"><a href="{esc(a["pdf"])}" target="_blank" rel="noopener noreferrer">Скан в музее Востока<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg></a><a href="{esc(a["docx"])}" download>Скачать документом<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></svg></a><a href="{esc(a["forum"])}" target="_blank" rel="noopener noreferrer">На форуме<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg></a></div></article>'

def main():
 template=(ROOT/'templates/app.html').read_text();template=re.sub(r'202611\d{2}-\d+(?:-local)?',VERSION,template);catalog=json.loads((DIST/'catalog.json').read_text());books={};pages=[];searchdir=DIST/'data/search';searchdir.mkdir(exist_ok=True)
 for book in catalog:
  bid=book['id'];rows=json.loads((DIST/'data'/f'{bid}.json').read_text());bookslug=SLUGS.get(bid,'grani-'+book['title'][-4:]);parts=[slug(row,i) for i,row in enumerate(rows)];seen=set()
  for i,part in enumerate(parts):
   if part in seen:parts[i]=part+'-'+str(i+1)
   seen.add(parts[i])
  order=sorted((i for i,row in enumerate(rows) if not row.get('omitFromReader')),key=lambda i:rows[i].get('readingOrder',i));books[str(bid)]={'slug':bookslug,'parts':parts,'first':book.get('startIndex',order[0]),'title':book['title']}
  with (searchdir/f'{bid}.jsonl').open('w') as index:
   for i,row in enumerate(rows):
    if row.get('omitFromReader'):continue
    record={k:row[k] for k in ['title','text','number','coordinate','roman','date','letter','section'] if k in row};record['hash']=f'#read/{bid}/{i}';index.write(json.dumps(record,ensure_ascii=False,separators=(',',':'))+'\n')
  for pos,i in enumerate(order):
   row=rows[i];path=f'books/{bookslug}/{parts[i]}/';num=label(row,i);heading=(str(row['title']) if book.get('kind')=='archive-notebook' else 'Письмо #'+num if row.get('letter') else '§'+num if row.get('number') else num);date=row.get('date','');text=row.get('text','');body=safe_reading_html(row.get('html') or text_html(text));title=book['title']+' — '+heading
   nav='<nav class="paging" aria-label="Параграфы">'
   if pos:nav+=f'<a href="books/{bookslug}/{parts[order[pos-1]]}/">← {esc(label(rows[order[pos-1]],order[pos-1]))}</a>'
   nav+=f'<span aria-current="page">{esc(num if book.get("kind")=="archive-notebook" else heading)}</span>'
   if pos+1<len(order):nav+=f'<a href="books/{bookslug}/{parts[order[pos+1]]}/">{esc(label(rows[order[pos+1]],order[pos+1]))} →</a>'
   nav+='</nav>'
   metadata=('<details class="archive-reader-info"><summary>О тетради · № '+esc(book['archive']['archiveNumber'])+'</summary>'+archive_card(book,False)+'</details>') if book.get('kind')=='archive-notebook' else ''
   if bid==85:metadata='<details class="archive-reader-info archive-reader-info-327"><summary><span class="archive-info-toggle" aria-hidden="true"><svg class="archive-info-dots" viewBox="0 0 12 2"><circle cx="1" cy="1" r="1"/><circle cx="6" cy="1" r="1"/><circle cx="11" cy="1" r="1"/></svg><svg class="archive-info-cross" viewBox="0 0 24 24"><path d="m5 5 14 14M5 19 19 5"/></svg></span><span>О тетради</span></summary>'+archive_card(book,False)+'</details>'
   content=f'<div class="book-heading"><h1>{esc("Тетради Урусвати" if book.get("kind")=="archive-notebook" else book["title"])}</h1></div>{metadata}<article id="content"><h2 class="paragraph-meta-label">{esc(heading)}{", "+esc(date) if date else ""}</h2><div class="text rich-text">{body}</div>{nav}</article>'
   pages.append((path,f'#read/{bid}/{i}',title,text,content,'reader archive-reader-327' if bid==85 else 'reader',book))
 ur=json.loads((DIST/'data/urusvati.json').read_text());letters=ur.get('letters',{});cards=ur.get('cards',[])
 with (searchdir/'urusvati.jsonl').open('w') as index:
  for i,row in enumerate(cards):index.write(json.dumps({**{k:row[k] for k in ['title','text','date'] if k in row},'title':'Международная политика · '+str(row['number']),'section':True,'hash':f'#worlds/157/{i}'},ensure_ascii=False)+'\n')
  for pid,row in letters.items():
   index.write(json.dumps({**{k:row[k] for k in ['title','text','date'] if k in row},'section':True,'hash':f'#notebook/{pid}'},ensure_ascii=False)+'\n')
   content=f'<h1>Тетради Урусвати</h1><article id="content"><h2>{esc(row["title"])}</h2><div class="text rich-text">{safe_reading_html(row.get("html") or text_html(row.get("text","")))}</div></article>'
   pages.append((f'notebooks/{pid}/',f'#notebook/{pid}',row['title']+' — Тетради Урусвати',row.get('text',''),content,'reader urusvati-reader',None))
 for start in range(0,len(cards),5):
  page=start//5+1;selected=cards[start:start+5];content='<h1>Тетради Урусвати</h1><h2>Международная политика</h2>'
  for i,row in enumerate(selected,start):
   content+=f'<article class="urusvati-selection" id="selection-{row["id"]}"><h2>Подборка #{esc(row["number"])}</h2><div class="text rich-text">{safe_reading_html(row.get("html") or text_html(row.get("text","")))}</div></article>'
  content+='<nav class="urusvati-pagination" aria-label="Страницы подборок">'+''.join(f'<a href="worlds/international-politics/page/{p}/">{p}</a>' for p in range(max(1,page-2),min((len(cards)+4)//5,page+2)+1))+'</nav>'
  pages.append((f'worlds/international-politics/page/{page}/',f'#worlds-page/157/{page}',f'Международная политика — страница {page}',selected[0].get('text',''),content,'reader urusvati-reader',None))
 faq_items=json.loads((ROOT/'faq_content.json').read_text())
 faq_content='<h1>О проекте</h1><p class="faq-intro">Коротко о библиотеке, чтении без интернета, избранном и профиле.</p><div class="faq-list">'+''.join('<details class="faq-card"><summary>'+esc(item['question'])+'</summary><div class="faq-answer">'+''.join('<p>'+esc(answer)+'</p>' for answer in item['answers'])+'</div></details>' for item in faq_items)+'</div>'
 pages.append(('faq/','#faq','О проекте — Библиотека Агни Йоги','Ответы о библиотеке, книгах без интернета, избранном, синхронизации и регистрации.',faq_content,'faq-page',None))
 legal_faq='<article><h1>О проекте</h1><p class="faq-intro">Коротко о библиотеке, чтении без интернета, избранном и профиле.</p><div class="faq-list">'+''.join('<details class="faq-card"><summary>'+esc(item['question'])+'</summary><div class="faq-answer">'+''.join('<p>'+esc(answer)+'</p>' for answer in item['answers'])+'</div></details>' for item in faq_items)+'</div></article>'
 (DIST/'legal'/'faq.html').write_text('<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>О проекте — Библиотека Агни Йоги</title><meta name="description" content="Ответы о библиотеке, книгах без интернета, избранном, синхронизации и регистрации."></head><body>'+legal_faq+'</body></html>')
 legal_pages=[]
 for name in ['privacy','personal-data']:
  source=(DIST/'legal'/f'{name}.html').read_text()
  article=re.search(r'<article[^>]*>(.*?)</article>',source,re.S).group(1)
  title=html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>',article,re.S).group(1))
  legal_pages.append((name,title,article))
 manifest={'version':VERSION,'books':books,'notebooks':list(letters),'worldPages':(len(cards)+4)//5};dump(DIST/'routes-manifest.json',manifest)
 script='<script type="application/json" id="library-route">{}</script>'
 def page_html(path,route,title,text,content,classes,book=None,noindex=False):
  result=template;depth=len([x for x in path.split('/') if x]);result=result.replace('<head>','<head><base href="'+('../'*depth if depth else './')+'">',1)
  result=re.sub(r'<title>.*?</title>','<title>'+esc(title)+'</title>',result,count=1);description=re.sub(r'\s+',' ',text).strip()[:170] or 'Книги Агни Йоги, личная библиотека и поиск по текстам.'
  result=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="'+esc(description)+'">',result,count=1);result=re.sub(r'<link rel="canonical" href="[^"]*">','<link rel="canonical" href="'+BASE+path+'">',result,count=1)
  result=re.sub(r'<meta property="og:title" content="[^"]*">','<meta property="og:title" content="'+esc(title)+'">',result,count=1);result=re.sub(r'<meta property="og:url" content="[^"]*">','<meta property="og:url" content="'+BASE+path+'">',result,count=1);result=re.sub(r'<meta property="og:description" content="[^"]*">','<meta property="og:description" content="'+esc(description)+'">',result,count=1)
  if noindex:result=result.replace('name="robots" content="index,follow"','name="robots" content="noindex,follow"')
  result=re.sub(r'<main id="app">.*?</main>',lambda _:f'<main id="app" class="{classes}" data-server-rendered="true">{content}</main>',result,flags=re.S)
  result=result.replace('</head>',script.format(json.dumps({'hash':route,'canonical':BASE+path},ensure_ascii=False).replace('<','\\u003c'))+'</head>')
  schema={'@context':'https://schema.org','@type':'FAQPage' if route=='#faq' else ('Book' if book else 'WebPage'),'name':book['title'] if book else title,'url':BASE+path,'inLanguage':'ru','description':description}
  if route=='#faq':schema['mainEntity']=[{'@type':'Question','name':item['question'],'acceptedAnswer':{'@type':'Answer','text':' '.join(item['answers'])}} for item in faq_items]
  result=result.replace('</head>','<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')+'</script></head>')
  return result
 for path,route,title,text,content,classes,book in pages:
  target=DIST/path/'index.html';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(page_html(path,route,title,text,content,classes,book))
 for name,title,article in legal_pages:
  (DIST/'legal'/f'{name}.html').write_text(page_html('legal/', '#'+name,title+' — Библиотека Агни Йоги',title,'<article>'+article+'</article>','legal-page',noindex=True))
 home='<div class="home-search"><form action="search/" role="search"><label class="search"><input name="q" type="search" placeholder="Поиск по текстам" aria-label="Поиск по текстам"></label></form></div><h1>Агни Йога</h1>'
 groups=[('Учение',[b for b in catalog if not b['title'].startswith('Грани') and b.get('group') not in ('additional','mahatma','archive')]),('Другие книги',[b for b in catalog if b.get('group')=='additional']),('Грани Агни Йоги',[b for b in catalog if b['title'].startswith('Грани')]),('Письма Махатм',[b for b in catalog if b.get('group')=='mahatma'])]
 for title,group in groups:
  if title=='Другие книги':home+='<hr class="library-divider">'
  elif title!='Учение':home+='<h2>'+title+'</h2>'
  home+='<div class="catalog">'+''.join(f'<a class="book" href="books/{books[str(b["id"])]["slug"]}/{books[str(b["id"])]["parts"][books[str(b["id"])]["first"]]}/">{esc(b.get("homeLabel") or b["title"])}</a>' for b in group)+'</div>'
 home+='<h2>Тетради Урусвати</h2><div class="catalog urusvati-books"><a class="book" href="books/tetrad-327/intro-3/">Тетрадь № 327</a><a class="book" href="worlds/international-politics/page/1/">Миры земные и Тонкие</a></div>'
 (DIST/'index.html').write_text(page_html('','#','Библиотека Агни Йоги — книги Учения, Грани и Письма Махатм','Читайте книги Агни Йоги, Грани, Письма Махатм и тетради Урусвати.',home,'home'))
 for path,route,title in [('offline/','#offline','Книги без интернета'),('favorites/','#favorites','Избранное'),('search/','#search//1/all','Поиск по книгам')]:
  target=DIST/path/'index.html';target.parent.mkdir(exist_ok=True);target.write_text(page_html(path,route,title,'',f'<h1>{title}</h1><p>Для поиска и личной библиотеки включите JavaScript.</p>','',noindex=True))
 urls=[BASE]+[BASE+p[0] for p in pages];(DIST/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+esc(u)+'</loc></url>' for u in urls)+'</urlset>')
 print(f'Built {len(pages)} public reading pages, {len(books)} books; no account data included')
if __name__=='__main__':main()
