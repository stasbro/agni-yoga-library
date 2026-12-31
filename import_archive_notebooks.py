"""Import supplied DOCX editions without executing or altering originals."""
from pathlib import Path
from xml.etree import ElementTree as E
import zipfile,json,re,html,shutil,collections
ROOT=Path(__file__).resolve().parent
DIST=ROOT/'dist'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
BATCH_NUMBERS=('304','305','307','308','309','310','312','313','314','315','317','318','319','320','321','322','323','324','325.2')
BOOK_IDS={'278':84,'327':85,'325.1':86,**{number:87+i for i,number in enumerate(BATCH_NUMBERS)}}
SPREAD=re.compile(r'^Разворот\s+(\d+[а-яa-z]?(?:[-–]\d+[а-яa-z]?)?)(?:[.]|\s|$)',re.I)
COLORS={'FF0000':'docx-red','333399':'docx-indigo','4472C4':'docx-blue','0070C0':'docx-blue','333333':'','000000':'','000099':'docx-navy','7F7F7F':'docx-gray','115098':'docx-deep-blue','28313F':'docx-ink'}
DATE=re.compile(r'^(?:М\.\s*)?(?:\[?\d{1,2}[.]\d{1,2}[.]\d{4}[^\]]*\]|\d{1,2}/\d{1,2}\s*\[\d{4}\]|\d{1,2}[-–][IVX]+(?:\.\[\d{4}\]|\.))',re.I)
def text(node):return ''.join(x.text or '' for x in node.iter(W+'t'))
def esc(s):return html.escape(s,quote=True)
def read_catalog(path):
 with zipfile.ZipFile(path) as z:
  ss=[text_shared(x) for x in E.fromstring(z.read('xl/sharedStrings.xml'))]
  result={}
  for row in E.fromstring(z.read('xl/worksheets/sheet1.xml')).iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'):
   vals={}
   for c in row:
    v=c.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v');value=v.text if v is not None else ''
    vals[re.sub(r'\d','',c.get('r',''))]=ss[int(value)] if c.get('t')=='s' and value else value
   number=format(float(vals['H']),'.10g') if re.fullmatch(r'\d+(?:\.\d+)?',vals.get('H','')) else vals.get('H')
   if number in BOOK_IDS:result[number]=vals
  return result
def text_shared(x):return ''.join(n.text or '' for n in x.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t'))
def paragraph(p,notes,used,numbered=False):
 parts=[]
 for run in p.iter(W+'r'):
  value=''.join((n.text or '') if n.tag==W+'t' else '\n' if n.tag==W+'br' else '\t' if n.tag==W+'tab' else '' for n in run)
  if value:
   value=esc(value).replace('\n','<br>');prop=run.find(W+'rPr')
   if prop is not None:
    for tag,wrap in [('i','em'),('b','strong'),('u','u')]:
     mark=prop.find(W+tag)
     if mark is not None and mark.get(W+'val') not in ('0','false','none'):value=f'<{wrap}>{value}</{wrap}>'
    color=prop.find(W+'color')
    if color is not None and COLORS.get(color.get(W+'val')):value='<span class="'+COLORS[color.get(W+'val')]+'">'+value+'</span>'
    strike=prop.find(W+'strike')
    if strike is not None and strike.get(W+'val') not in ('0','false','none'):value='<span class="docx-strike">'+value+'</span>'
    highlight=prop.find(W+'highlight')
    if highlight is not None and highlight.get(W+'val')=='cyan':value='<span class="docx-cyan">'+value+'</span>'
   parts.append(value)
  for ref in run.findall(W+'footnoteReference'):
   nid=ref.get(W+'id');note=notes[nid];used.append(nid)
   if numbered:
    parts.append(f'<span class="docx-note-ref docx-note-number docx-note-{nid}">{nid}</span>');continue
   # Attach the native footnote to the preceding word, keeping nested emphasis/colour.
   anchored=False
   for part_index in range(len(parts)-1,-1,-1):
    chunks=re.split('(<[^>]+>)',parts[part_index])
    for i in range(len(chunks)-1,-1,-1):
     if not chunks[i] or chunks[i].startswith('<'):continue
     match=re.search(r'(\S*\w\S*)(\s*)$',chunks[i])
     if not match:continue
     chunks[i]=chunks[i][:match.start()]+f'<span class="docx-note-ref docx-note-{nid}">{match[1]}</span>'+match[2]
     parts[part_index]=''.join(chunks);anchored=True;break
    if anchored:break
   if anchored:pass
   else:parts.append(f'<span class="docx-note-ref docx-note-{nid}">Примечание</span>')
 return '<p>'+''.join(parts)+'</p>' if parts else ''
def import_doc(path,number,meta,archive_overrides=None):
 numbered=number!='278'
 preserve_order=bool((archive_overrides or {}).get('preserveSourceOrder'))
 with zipfile.ZipFile(path) as z:
  body=E.fromstring(z.read('word/document.xml')).find(W+'body')
  notes={n.get(W+'id'):{'id':'docx-'+n.get(W+'id'),'label':'Примечание '+n.get(W+'id'),'numbered':numbered,'number':n.get(W+'id'),'text':'\n\n'.join(text(p) for p in n.findall(W+'p') if text(p)),'html':''.join(paragraph(p,{},[]) for p in n.findall(W+'p'))} for n in (E.fromstring(z.read('word/footnotes.xml')) if 'word/footnotes.xml' in z.namelist() else []) if int(n.get(W+'id'))>0}
  colors=collections.Counter(c.get(W+'val') for c in body.iter(W+'color'))
  unknown=set(colors)-COLORS.keys()
  if unknown:raise ValueError('Unsupported colours: '+str(unknown))
  cover=[]
  if preserve_order:
   cover_started=False
   for block in body:
    if SPREAD.match(text(block).strip()):break
    if cover_started and block.tag==W+'p' and text(block).strip() and not re.fullmatch(r'[-–—_\s]{3,}',text(block).strip()):cover.append(block)
    if text(block).startswith('Примечания и дополнения'):cover_started=True
  rows=[];current=[];title='Начальные записи';spread='';started=False;dated=False;used=[];record_notes=[]
  def flush():
   nonlocal current,record_notes
   if not current:return
   markup=''.join(current);plain_markup=re.sub(r'<span class="docx-note-ref docx-note-number docx-note-\d+">\d+</span>','',markup);plain=re.sub('<[^>]+>','',plain_markup.replace('</p>','\n\n')).strip()
   if not plain:return
   i=len(rows)
   display_title=title
   if numbered:
    if title.startswith('Разворот '):
     display_title=re.sub(r'^Разворот\s+(\d+).*',r'Разворот № \1',title)
     markup=re.sub(r'^<p class="source-spread">.*?</p>','',markup,count=1)
     if preserve_order:
      caption=SPREAD.sub('',title,count=1).strip(' .')
      if caption:markup='<p><em>'+esc(caption)+'</em></p>'+markup
    markup=re.sub(r'<p class="source-spread">Разворот\s+(\d+)[^<]*</p>',r'<p class="source-spread">Разворот № \1</p>',markup)
   if numbered:
    markup=markup.replace('Ниведиты</span></p><p><span class="docx-indigo">о</span>','Ниведиты</span> <span class="docx-indigo">о</span>')
    plain=plain.replace('Ниведиты\n\nо','Ниведиты о')
   rows.append({'title':display_title,'displayTitle':display_title,'tocTitle':display_title,'omitFromReader':number=='327' and i<2,'tocTitleExact':True,'section':True,'navLabel':str(i+1),'url':f'archive-notebook:{number}:{i}','text':html.unescape(plain),'html':markup,'notes':[notes[n] for n in dict.fromkeys(record_notes)],'spread':spread});current=[];record_notes=[]
  for child in body:
   if child.tag not in (W+'p',W+'tbl'):continue
   t=text(child).strip()
   if not started:
    if not t.startswith('Разворот '):continue
    started=True
   if SPREAD.match(t):
    if numbered:flush();title=t.rstrip('.')
    spread=t
    current.append('<p class="source-spread">'+esc(t)+'</p>')
    for block in cover:
     before=len(used);current.append(paragraph(block,notes,used,numbered));record_notes.extend(used[before:])
    cover=[]
    continue
   if DATE.match(t):
    # Initial sourced quotation in the aphorism book is not a date heading for the whole section.
    if number=='278':
     current=[part for part in current if part]
     pending=[]
     while current and (current[-1].startswith('<p class="source-spread">') or re.sub('<[^>]+>','',current[-1]).startswith('[Списано')):
      pending.insert(0,current.pop())
     flush();current=pending;title=DATE.match(t)[0].strip(' .');dated=True
   if re.fullmatch(r'[-–—_\s]{3,}',t):
    if not numbered:current.append('<hr class="notebook-rule">')
    continue
   if child.tag==W+'tbl':
    table='<table class="source-table"><tbody>'
    for tr in child.findall(W+'tr'):
     table+='<tr>'
     for tc in tr.findall(W+'tc'):
      table+='<td>'
      for p in tc.findall(W+'p'):
       before=len(used);table+=paragraph(p,notes,used,numbered);record_notes.extend(used[before:])
      table+='</td>'
     table+='</tr>'
    current.append(table+'</tbody></table>')
   else:
    before=len(used);current.append(paragraph(child,notes,used,numbered));record_notes.extend(used[before:])
  flush()
  if numbered:
   for source_order,row in enumerate(rows):
    spread_label=SPREAD.match(row['spread'])[1].replace('-', '–')
    spread_number=int(re.match(r'\d+',spread_label)[0])
    row.update(sourceOrder=source_order,navLabel=spread_label,readingOrder=spread_number,title=f'Разворот № {spread_label}',displayTitle=f'Разворот № {spread_label}')
    if preserve_order:
     row['readingOrder']=source_order
     row['pageSlug']='intro-'+spread_label.split('–')[0].replace('а','a')
    preview=re.sub(r'^Разворот[^\n]*(?:\n+|$)','',row['text']).strip()
    row['tocTitle']=(next((line for line in preview.split('\n') if len(line.strip())>30),preview.split('\n')[0]) if preserve_order else preview.split('\n')[0])[:180] or (SPREAD.sub('',row['spread'],count=1).strip(' .') if preserve_order else '') or 'Без текста'
    row['omitFromReader']=number=='327' and spread_number<3
   rows.sort(key=lambda row:row['readingOrder'])
  expected=[r.get(W+'id') for r in body.iter(W+'footnoteReference')]
  assert collections.Counter(expected)==collections.Counter(used),'Lost footnotes'
  (DIST/'data'/f'{BOOK_IDS[number]}.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')))
  target=DIST/'assets/notebooks'/f'{number}.docx';target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
  shutil.copy2(path,ROOT/'sources/notebooks'/path.name)
  info={'archiveNumber':number,'forumNumber':meta['Z'],'museumFile':('181' if number=='327' else '236'),'date':meta['J'],'spreads':69 if number=='327' else 66,'languages':meta['U'],'description':meta['I'],'sourceDescription':meta['W'],'edition':'01.01.2026','editor':'А. В. Владимиров','transcription':'Общественная группа «Тетради Урусвати» (А. Люфт)','pdf':'https://roerichsmuseum.website.yandexcloud.net/EIR/EIR-'+('181' if number=='327' else '236')+'.pdf','docx':f'assets/notebooks/{number}.docx','records':len(rows),'notes':len(used),'colors':dict(colors)}
  if number=='327':info['forum']='https://urusvati.group/viewtopic.php?t=287'
  if numbered:info['editorial']=[
   'Вставки в тексте курсивом, в том числе взятые в круглые скобки, являются комментариями или дополнением Е.И.Рерих; некоторые из таких дополнений или пометок Е.И.Рерих в оригинале выполнены чернилами красного цвета.',
   'Примечания и дополнения, выражающие нашу точку зрения, отмечены – А.В. Дополнения или вставки, с очевидностью и бесспорностью следующие из контекста, взяты в квадратные скобки, а выражающие наше мнение, взяты в наклонные скобки.'
  ]
  info.update(archive_overrides or {})
  return {'id':BOOK_IDS[number],'title':f'Тетрадь № {number}'+(' · Космическое право' if number=='327' else ' · Записи бесед с Учителем'),'kind':'archive-notebook','group':'archive','startIndex':1 if number=='278' else 2 if number=='327' else 0,'archive':info}
def main():
 root=next(Path(__import__('os').environ['NOTEBOOK_SOURCE']).glob('ТЕТРАДИ УРУСВАТИ*'));root=next(root.glob('03.*'))
 meta=read_catalog(next(root.glob('СВОД*.xlsx')))
 imported=[import_doc(next((root/'2026.01.02 (14)').glob('Тетр. '+number+' *.docx')),number,meta[number]) for number in ['278','327']]
 catalog=json.loads((DIST/'catalog.json').read_text());catalog=[x for x in catalog if x['id'] not in {book['id'] for book in imported}]+imported
 (DIST/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')))
 (ROOT/'sources/notebooks/import-report.json').write_text(json.dumps(imported,ensure_ascii=False,indent=2))
 print(json.dumps([b['archive'] for b in imported],ensure_ascii=False,indent=2))
def import_325_1():
 root=next((ROOT.parent).glob('ТЕТРАДИ*/03.*'))
 meta=read_catalog(next(root.glob('СВОД*.xlsx')))['325.1']
 source=next((root/'2026.01.02 (14)').glob('Тетр. 325.1 *.docx'))
 book=import_doc(source,'325.1',meta,{
  'layout':'spreads','museumFile':'281.1','date':'8 июня — 2 сентября 1955 года',
  'description':meta['I'],'pdf':'https://roerichsmuseum.website.yandexcloud.net/EIR/EIR-281.1.pdf',
  'forum':'https://urusvati.group/viewtopic.php?t=439',
  'sourceNotice':'В имени файла и сводном каталоге — тетрадь № 325.1; во вводной части документа указано «Тетрадь 325.2». Датировка в имени файла: 08.06.1955–02.09.1955; в одной из колонок каталога начало датировано 03.06.1955. Первый блок источника объединяет развороты 1–3; далее сохранены развороты 4–66.'
 })
 catalog=json.loads((DIST/'catalog.json').read_text())
 catalog=[item for item in catalog if item['id']!=book['id']]+[book]
 (DIST/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')))
 (ROOT/'sources/notebooks/import-325.1-report.json').write_text(json.dumps(book,ensure_ascii=False,indent=2))
 print(json.dumps(book,ensure_ascii=False,indent=2))

def import_batch():
 root=next(ROOT.parent.glob('ТЕТРАДИ*/03.*'));metadata=read_catalog(next(root.glob('СВОД*.xlsx')))
 decisions={
  '304':'Сохранены передний и задний форзацы, а также пометка о пустом развороте 44. В DOCX 64 блока, в каталоге 63 разворота; число каталога не исправлено.',
  '305':'Развороты 11–187 обозначены в источнике как пустые: оставлена одна страница с этой пометкой. В DOCX 11 блоков, в описании 9 исписанных разворотов; это разные показатели.',
  '307':'Нумерация 1–60 последовательна. Цветные фрагменты и примечания сохранены; оснований менять структуру не найдено.',
  '308':'Сохранены русский и английский тексты и печатная страница на развороте 67. В DOCX 74 блока, в каталоге 73 разворота. Разные синие оттенки и серый текст сохранены с адаптацией контраста к теме.',
  '309':'Сохранены развороты 1–91 и пометка о пустом развороте 60. В каталоге 90 разворотов, во вводной части DOCX 91; нумерация не исправлена.',
  '310':'Сохранены надпись на обложке «Опыт», пустой диапазон 29–51 и исходная последовательность: 1–28, 29–51, 52, 53, 57, 56, 55, 54. Последние записи читаются с заднего форзаца в обратном направлении; числовая сортировка здесь разорвала бы текст. В DOCX 35 блоков, в каталоге 34 разворота.',
  '312':'В имени файла и каталоге указано начало 07.06.1954, во вводной строке DOCX — 11.08.1954. Для карточки взята датировка каталога, расхождение сохранено. Передний форзац с пометкой о пустых страницах оставлен.',
  '313':'Первый блок 1–2 не разделён искусственно. Сохранены чистый разворот 23, задний форзац 61 и бирюзовая подсветка слогов в примечании. Получилось 60 страниц чтения при 61 развороте в описании.',
  '314':'Разворот 20а сохранён отдельной страницей между 20 и 21, с адресом intro-20a. В DOCX 64 блока, нумерация заканчивается на 63, в описании и каталоге указано 62. Номера не перенумерованы.',
  '315':'Сохранены все развороты 1–65, включая пустой передний форзац. В описании и каталоге 64 исписанных разворота; пустой форзац не скрыт и не назван потерянным текстом.',
  '317':'Надписи на обложке «Списано на Листках», «Дневник», «Окт[ябрь] 6 – 1954 г.» сохранены на первой странице вместе с пометкой о пустом развороте. Основной текст и красная вставка не изменены.',
  '318':'На первой странице сохранены надписи «Ночная», «Ноябрь 54» и предупреждение источника: «Несколько страниц остались не списанными». Отсутствующая расшифровка не восстанавливалась.',
  '319':'Начальный объединённый разворот 1–2 сохранён одним блоком, затем 3–64. Получилось 63 страницы чтения, а не 64 искусственно созданных страницы.',
  '320':'Сохранены объединённый блок 1–2 и пустой диапазон 6–10 одной страницей. Заглавие «Записи о событиях идущих» взято из источника. Примечаний в DOCX нет: новые не добавлялись.',
  '321':'Сохранены надписи обложки, объединённый разворот 1–2 и все красные фрагменты. Далее исходные номера 3–65; даты внутри разворота не разбивают страницу.',
  '322':'В DOCX присутствуют развороты 1–65, а во вводной части и каталоге указано 66. Несуществующий разворот 66 не создан; задний форзац 65 сохранён. Зачёркнутые слова «яро» и «тут» оставлены зачёркнутыми, а не удалены.',
  '323':'Первый блок 1–2 сохранён целиком, далее 3–66, включая задний форзац. Получилось 65 страниц чтения; исходные номера сохранены.',
  '324':'Первый блок 1–2 сохранён целиком, далее 3–66, включая задний форзац. Получилось 65 страниц чтения; исходные номера сохранены.',
  '325.2':'Нумерация продолжает № 325.1: страницы 67–69, без сброса к единице. Сохранены пояснение о продолжении нумерации и помета обложки второй тетради. В каталоге 4 разворота и датировка «1950-е», в DOCX 3 блока и 9 PDF-страниц. Даты июня–сентября 1955 из общей вводной строки не объявлены датами этих дополнений.'
 }
 imported=[]
 for number in BATCH_NUMBERS:
  path=next((root/'2026.01.02 (14)').glob('Тетр. '+number+' *'))
  with zipfile.ZipFile(path) as z:
   links=[rel.get('Target','') for rel in E.fromstring(z.read('word/_rels/document.xml.rels')) if rel.get('TargetMode')=='External']
   pdf=next(link for link in links if re.fullmatch(r'https://roerichsmuseum\.website\.yandexcloud\.net/EIR/EIR-[\d.]+\.pdf',link))
   forum=next(link for link in links if re.fullmatch(r'https://urusvati\.group/viewtopic\.php\?t=\d+',link))
  meta=metadata[number]
  book=import_doc(path,number,meta,{
   'layout':'spreads','preserveSourceOrder':True,'museumFile':pdf.rsplit('EIR-',1)[1][:-4],
   'date':meta['J'].replace(' - ',' — '),'spreads':int(meta['L']),
   'pdf':pdf,'forum':forum,'sourceNotice':decisions[number]
  })
  rows=json.loads((DIST/'data'/f'{book["id"]}.json').read_text());count=len(rows)
  book['archive']['firstPart']=rows[0]['pageSlug']
  book['archive']['extent']=str(count)+' '+('страница чтения' if count%10==1 and count%100!=11 else 'страницы чтения' if count%10 in [2,3,4] and count%100 not in [12,13,14] else 'страниц чтения')
  suffix={'310':'Опыт','320':'Записи о событиях идущих','325.2':'Добавления к книге «Беспредельность»'}.get(number,'Записи бесед с Учителем')
  book['title']=f'Тетрадь № {number} · {suffix}'
  imported.append(book)
 catalog=json.loads((DIST/'catalog.json').read_text());ids={book['id'] for book in imported}
 (DIST/'catalog.json').write_text(json.dumps([book for book in catalog if book['id'] not in ids]+imported,ensure_ascii=False,separators=(',',':')))
 (ROOT/'sources/notebooks/import-batch-report.json').write_text(json.dumps(imported,ensure_ascii=False,indent=2))
 report=['# Импорт 19 тетрадей — 17 ноября 2026','',
  'Все изменения локальные. Основной текст сверен с DOCX; источники и копии для скачивания сохранены без изменений. Ссылки на музей и форум извлечены из DOCX. Сканы не скачивались и не публиковались.',
  '', 'Число страниц чтения — число исходных блоков расшифровки, а не число исписанных разворотов каталога или страниц PDF. Пустые диапазоны оставлены одним блоком. Все исходные пометы, неполные слова и неразборчивые места сохранены; неподтверждённые чтения не добавлялись.', '',
  '| Тетрадь | Страниц чтения | Примечаний | Решения и особенности |','| --- | ---: | ---: | --- |']
 for book in imported:
  a=book['archive'];number=a['archiveNumber'];rows=json.loads((DIST/'data'/f'{book["id"]}.json').read_text());first=rows[0]['pageSlug']
  report.append(f'| [№ {number}](http://localhost:8765/books/tetrad-{number.replace(".","-")}/{first}/) | {len(rows)} | {a["notes"]} | {decisions[number]} |')
 (ROOT/'NOTEBOOKS_BATCH_2026-11-17.md').write_text('\n'.join(report)+'\n')
 print(json.dumps([{'number':b['archive']['archiveNumber'],'id':b['id'],'pages':b['archive']['records'],'notes':b['archive']['notes']} for b in imported],ensure_ascii=False))

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--notebook',choices=['325.1']);parser.add_argument('--batch',action='store_true')
 args=parser.parse_args()
 if args.batch:import_batch()
 elif args.notebook:import_325_1()
 else:main()
