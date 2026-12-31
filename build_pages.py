"""Build crawlable public HTML and compact routing/search manifests. No account data."""
import json,re,html,hashlib
from safe_markup import safe_reading_html
from home_content import render_home
from journal_content import journal_page, journal_article, ARTICLE, ARTICLE_PATH, ARTICLES
from library_sections import LIBRARY_SECTIONS, render_library_section
from topic_collections import import_collections, collection_fallback
from notebook_catalog import render_notebook_catalog, notebook_entries
from notebook_cards import notebook_card, notebook_details
from information_pages import about_page, cooperation_page, COLLABORATION_PREVIEW
from publication_history import publication_history_page
from notebook_editorial import notebook_display, EDITORIAL_NOTES
from notebook_duplicate_pages import annotate_notebook_duplicate_pages, canonical_reader_index, notebook_lacunae
from display_dates import display_date
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parent;DIST=ROOT/'dist';BASE='https://dalekozashli.ru/ay/';VERSION='20261213-5'
SLUGS={67:'zov',68:'ozarenie',69:'obshchina',70:'agni-yoga',71:'bespredelnost-1',72:'bespredelnost-2',73:'ierarkhiya',74:'serdtse',75:'mir-ognennyi-1',76:'mir-ognennyi-2',77:'mir-ognennyi-3',78:'aum',79:'bratstvo',80:'nadzemnoe-1',81:'nadzemnoe-2',82:'nadzemnoe-3',84:'tetrad-278',85:'tetrad-327',86:'tetrad-325-1',83:'pisma-makhatm',65:'kriptogrammy-vostoka',64:'osnovy-buddizma',41:'naputstvie-vozhdyu'}
def dump(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')))
def esc(v):return html.escape(str(v),quote=True)
def text_html(text):return ''.join('<p>'+esc(p).replace('\n','<br>')+'</p>' for p in re.split(r'\n\s*\n',text or '') if p.strip())
def label(row,i):return str(row.get('coordinate') or row.get('number') or row.get('roman') or row.get('navLabel') or row.get('displayTitle') or row.get('title') or i+1)
def reader_label(book,row,i):
 return str(row.get('navLabel') or row.get('title') or i+1) if book.get('kind')=='archive-notebook' else label(row,i)
def slug(row,i):
 if row.get('pageSlug'):return row['pageSlug']
 if row.get('spread') and row.get('readingOrder') is not None:return 'intro-'+str(row['readingOrder'])
 if row.get('number') or row.get('coordinate'):return re.sub('[^a-z0-9-]+','-',str(row.get('coordinate') or row['number']).lower()).strip('-') or str(i+1)
 return 'intro-'+str(i+1)
def archive_card(book,reading=True):
 a=book['archive'];read_url='books/'+SLUGS[book['id']]+'/'+(a.get('firstPart') or 'intro-'+str(book.get('startIndex',0)+1))+'/' if reading else None
 return notebook_card(book,read_url)

def archive_card_327(book,reading=True):return archive_card(book,reading)

def main(ui_only=False):
 for folder in ('shelf','sections','journal-content','legal','data/search'):
  (DIST/folder).mkdir(parents=True,exist_ok=True)
 template=(ROOT/'templates/app.html').read_text();template=re.sub(r'(?<=\?v=)2026\d{4}-\d+(?:-local)?',VERSION,template);catalog=json.loads((DIST/'catalog.json').read_text());books={};source_dates={};pages=[];aliases={};searchdir=DIST/'data/search';searchdir.mkdir(exist_ok=True)
 SLUGS.update({book['id']:'tetrad-'+book['archive']['archiveNumber'].replace('.','-') for book in catalog if book.get('kind')=='archive-notebook'})
 for book in catalog:
  bid=book['id'];rows=json.loads((DIST/'data'/f'{bid}.json').read_text());bookslug=SLUGS.get(bid,'grani-'+book['title'][-4:]);parts=[slug(row,i) for i,row in enumerate(rows)];seen=set()
  source_dates.update({(bid,i):row.get('date','') for i,row in enumerate(rows)})
  for i,part in enumerate(parts):
   if part in seen:parts[i]=part+'-'+str(i+1)
   seen.add(parts[i])
  duplicates=annotate_notebook_duplicate_pages(book,rows,parts)
  visible=[i for i,row in enumerate(rows) if not row.get('omitFromReader')]
  order=sorted((i for i in visible if i not in duplicates),key=lambda i:rows[i].get('readingOrder',i));books[str(bid)]={'slug':bookslug,'parts':parts,'first':book.get('startIndex',order[0]),'title':book['title']}
  if duplicates:books[str(bid)]['readerDuplicates']=duplicates
  lacunae=notebook_lacunae(book,parts,duplicates)
  if lacunae:books[str(bid)]['readerLacunae']=lacunae
  positions={i:pos for pos,i in enumerate(order)}
  with (searchdir/f'{bid}.jsonl').open('w') as index:
   for i,row in enumerate(rows):
    if row.get('omitFromReader') or i in duplicates:continue
    record={k:row[k] for k in ['title','text','number','coordinate','roman','date','letter','section'] if k in row};record['hash']=f'#read/{bid}/{i}';index.write(json.dumps(record,ensure_ascii=False,separators=(',',':'))+'\n')
  if book.get('kind')=='archive-notebook' and not ui_only:
   for i,row in enumerate(rows):row['display']=notebook_display(row,bid,i)
   dump(DIST/'data'/f'{bid}.json',[{k:v for k,v in row.items() if k!='readerDuplicateOf'} for row in rows])
  for i in order + list(duplicates):
   canonical=canonical_reader_index(rows[i],i);pos=positions[canonical]
   row={**rows[i],**rows[i].get('display',{})}
   path=f'books/{bookslug}/{parts[i]}/';num=reader_label(book,row,i);heading=(str(row['title']) if book.get('kind')=='archive-notebook' else 'Письмо #'+num if row.get('letter') else '§'+num if row.get('number') else num);date=row.get('date','');text=row.get('text','');body=safe_reading_html(row.get('html') or text_html(text));title=book['title']+' — '+heading
   alias=''
   if i!=canonical:
    primary=f'books/{bookslug}/{parts[canonical]}/';aliases[path]=primary
    alias=f'<p><a href="{esc(primary)}">К основному развороту →</a></p>'
   gap=lacunae.get(canonical)
   notice=(f'<p class="notebook-lacuna">Разворот {gap["label"]} отсутствует в этой редакции. '
           f'<a href="{esc(gap["scan"])}" target="_blank" rel="noopener noreferrer">Скан рукописи ↗</a> · '
           f'<a href="{esc(gap["forum"])}" target="_blank" rel="noopener noreferrer">Расшифровка на форуме ↗</a></p>') if gap else ''
   nav=alias+notice+'<nav class="paging" aria-label="Параграфы">'
   if pos:nav+=f'<a rel="prev" href="books/{bookslug}/{parts[order[pos-1]]}/">← {esc(reader_label(book,rows[order[pos-1]],order[pos-1]))}</a>'
   nav+=f'<span aria-current="page">{esc(num if book.get("kind")=="archive-notebook" else heading)}</span>'
   if pos+1<len(order):nav+=f'<a rel="next" href="books/{bookslug}/{parts[order[pos+1]]}/">{esc(reader_label(book,rows[order[pos+1]],order[pos+1]))} →</a>'
   nav+='</nav>'
   metadata=notebook_details(book,archive_card(book,False)) if book.get('kind')=='archive-notebook' else ''
   book_heading='<a href="urusvati/">Тетради Урусвати</a>' if book.get('kind')=='archive-notebook' else esc(book['title']) if book.get('group')=='additional' else esc(book['title'])
   content=f'<div class="book-heading"><h1>{book_heading}</h1></div>{metadata}<article id="content"><h2 class="paragraph-meta-label">{esc(heading)}{", "+esc(display_date(date)) if date else ""}</h2><div class="text rich-text{" editorial-text" if book.get("kind")=="archive-notebook" else ""}"{" data-verbatim" if book.get("kind")=="archive-notebook" else ""}>{body}</div>{nav}</article>'
   pages.append((path,f'#read/{bid}/{i}',title,text,content,'reader archive-reader-327' if bid==85 or book.get('archive',{}).get('layout')=='spreads' else 'reader',book))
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
 for key,(section_title,_) in LIBRARY_SECTIONS.items():
  fragment=render_library_section(catalog,books,key)
  target=DIST/'sections'/f'{key}.html';target.parent.mkdir(exist_ok=True);target.write_text(fragment)
  pages.append((key+'/', '#section/'+key, section_title+' — Библиотека Агни Йоги', section_title, fragment,'home figma-pages section-page section-'+key,None))
 (DIST/'journal-content').mkdir(exist_ok=True)
 (DIST/'journal-content/index.html').write_text(journal_page())
 pages.append(('journal/','#journal','Журнал — Библиотека Агни Йоги','Статьи о книгах, Учении и его культурном контексте.',journal_page(),'figma-pages journal-page',None))
 for article_slug,article in ARTICLES.items():
  fragment=journal_article(article_slug)
  (DIST/'journal-content'/f'{article_slug}.html').write_text(fragment)
  pages.append(('journal/'+article_slug+'/','#journal/'+article_slug,article['title']+' — Журнал',article['title'],fragment,'figma-pages journal-article-page',None))
 collection_manifest,collection_topics=import_collections(DIST,books,source_dates)
 for topic in collection_topics:
  pages.append((f'collections/{topic["id"]}/',f'#collection/{topic["id"]}',topic['name']+' — Тетради Урусвати',topic['name'],collection_fallback(topic),'reader collection-reader',None))
 dump(DIST/'notebook-index.json',notebook_entries(catalog,books))
 notebook_catalog=render_notebook_catalog(catalog,books)
 (DIST/'notebook-catalog-content.html').write_text(notebook_catalog)
 pages.append(('urusvati/','#notebooks-catalog','Тетради Урусвати — каталог по разделам и годам','Рукописное наследие Елены Рерих: каталог тетрадей по разделам и годам, поиск по текстам.',notebook_catalog,'notebook-catalog-page',None))
 faq_items=json.loads((ROOT/'faq_content.json').read_text())
 faq_content=about_page(faq_items)
 pages.append(('faq/','#faq','О библиотеке — Библиотека Агни Йоги','О библиотеке, работе с текстами и сотрудничестве.',faq_content,'information-page faq-page',None))
 history_content=publication_history_page()
 pages.append(('urusvati/publication-history/','#publication-history','История публикаций Тетрадей — Библиотека Агни Йоги','История публикации Тетрадей Елены Рерих: архивы, издатели и источники.',history_content,'information-page publication-history-page',None))
 for name, title, content in [('publication-history','История публикаций Тетрадей',history_content),('faq','О библиотеке',faq_content),('cooperation','Сотрудничество',cooperation_page())]:
  if name=='cooperation':
   pages.append(('cooperation/','#cooperation',title+' — Библиотека Агни Йоги','Подготовка Тетрадей Елены Рерих к публикации.',content,'information-page cooperation-page',None))
  (DIST/'legal'/f'{name}.html').write_text('<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>'+title+' — Библиотека Агни Йоги</title></head><body><article>'+content+'</article></body></html>')
 legal_pages=[]
 for name in ['privacy','personal-data']:
  source=(DIST/'legal'/f'{name}.html').read_text()
  article=re.search(r'<article[^>]*>(.*?)</article>',source,re.S).group(1)
  title=html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>',article,re.S).group(1))
  legal_pages.append((name,title,article))
 manifest={'version':VERSION,'books':books,'notebooks':list(letters),'worldPages':(len(cards)+4)//5};dump(DIST/'routes-manifest.json',manifest)
 script='<script type="application/json" id="library-route">{}</script>'
 def page_html(path,route,title,text,content,classes,book=None,noindex=False):
  page_url=BASE+aliases.get(path,path)
  result=template;depth=len([x for x in path.split('/') if x]);result=result.replace('<head>','<head><base href="'+('../'*depth if depth else './')+'">',1)
  result=re.sub(r'<title>.*?</title>','<title>'+esc(title)+'</title>',result,count=1);description=re.sub(r'\s+',' ',text).strip()[:170] or 'Книги Агни Йоги, личная библиотека и поиск по текстам.'
  result=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="'+esc(description)+'">',result,count=1);result=re.sub(r'<link rel="canonical" href="[^"]*">','<link rel="canonical" href="' +page_url+'">',result,count=1)
  result=re.sub(r'<meta property="og:title" content="[^"]*">','<meta property="og:title" content="'+esc(title)+'">',result,count=1);result=re.sub(r'<meta property="og:url" content="[^"]*">','<meta property="og:url" content="' +page_url+'">',result,count=1);result=re.sub(r'<meta property="og:description" content="[^"]*">','<meta property="og:description" content="'+esc(description)+'">',result,count=1)
  if noindex:result=result.replace('name="robots" content="index,follow"','name="robots" content="noindex,follow"')
  result=re.sub(r'<main id="app">.*?</main>',lambda _:f'<main id="app" class="{classes}" data-server-rendered="true">{content}</main>',result,flags=re.S)
  result=result.replace('</head>',script.format(json.dumps({'hash':route,'canonical':page_url},ensure_ascii=False).replace('<','\\u003c'))+'</head>')
  schema={'@context':'https://schema.org','@type':'FAQPage' if route=='#faq' else ('Book' if book else 'WebPage'),'name':book['title'] if book else title,'url':page_url,'inLanguage':'ru','description':description}
  if route=='#faq':schema['mainEntity']=[{'@type':'Question','name':item['question'],'acceptedAnswer':{'@type':'Answer','text':' '.join(item['answers'])}} for item in faq_items]
  result=result.replace('</head>','<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')+'</script></head>')
  return result
 for path,route,title,text,content,classes,book in pages:
  target=DIST/path/'index.html';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(page_html(path,route,title,text,content,classes,book))
 for name,title,article in legal_pages:
  (DIST/'legal'/f'{name}.html').write_text(page_html('legal/', '#'+name,title+' — Библиотека Агни Йоги',title,'<article>'+article+'</article>','legal-page',noindex=True))
 home=render_home(catalog,books)
 (DIST/'home-content.html').write_text(home)
 (DIST/'index.html').write_text(page_html('','#','Библиотека Агни Йоги — книги Учения, Грани и Письма Махатм','Читайте книги Агни Йоги, Грани, Письма Махатм и тетради Урусвати.',home,'home figma-pages'))
 for path,route,title in [('profile/','#profile','Профиль'),('offline/','#offline','Книги без интернета'),('favorites/','#favorites','Избранное'),('bookmarks/','#bookmarks','Закладки'),('search/','#search//1/all','Поиск по библиотеке')]:
  target=DIST/path/'index.html';target.parent.mkdir(exist_ok=True);target.write_text(page_html(path,route,title,'',f'<h1>{title}</h1><p>Для поиска и личной библиотеки включите JavaScript.</p>','',noindex=True))
 (DIST/'shelf').mkdir(exist_ok=True)
 (DIST/'shelf/index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=../"><title>Полка Агни Йоги</title><a href="../">Полка Агни Йоги на главной странице</a></html>')
 (DIST/'admin').mkdir(exist_ok=True);(DIST/'admin'/'index.html').write_text((DIST/'admin.html').read_text())
 urls=[BASE]+[BASE+p[0] for p in pages if p[0] not in aliases];(DIST/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+esc(u)+'</loc></url>' for u in urls)+'</urlset>')
 print(f'Built {len(pages)} public reading pages, {len(books)} books; no account data included')
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--ui-only',action='store_true',help='Reuse imported display text when only changing page interfaces')
 main(parser.parse_args().ui_only)
