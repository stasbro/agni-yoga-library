"""Import the two supplied DOCX editions without executing or altering originals."""
from pathlib import Path
from xml.etree import ElementTree as E
import zipfile,json,re,html,shutil,collections
ROOT=Path(__file__).resolve().parent
DIST=ROOT/'dist'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
BOOK_IDS={'278':84,'327':85}
COLORS={'FF0000':'docx-red','333399':'docx-indigo','4472C4':'docx-blue','333333':''}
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
   if vals.get('H') in ['278','327']:result[vals['H']]=vals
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
def import_doc(path,number,meta):
 with zipfile.ZipFile(path) as z:
  body=E.fromstring(z.read('word/document.xml')).find(W+'body')
  notes={n.get(W+'id'):{'id':'docx-'+n.get(W+'id'),'label':'Примечание '+n.get(W+'id'),'numbered':number=='327','number':n.get(W+'id'),'text':'\n\n'.join(text(p) for p in n.findall(W+'p') if text(p)),'html':''.join(paragraph(p,{},[]) for p in n.findall(W+'p'))} for n in E.fromstring(z.read('word/footnotes.xml')) if int(n.get(W+'id'))>0}
  colors=collections.Counter(c.get(W+'val') for c in body.iter(W+'color'))
  unknown=set(colors)-COLORS.keys()
  if unknown:raise ValueError('Unsupported colours: '+str(unknown))
  rows=[];current=[];title='Начальные записи';spread='';started=False;dated=False;used=[];record_notes=[]
  def flush():
   nonlocal current,record_notes
   if not current:return
   markup=''.join(current);plain_markup=re.sub(r'<span class="docx-note-ref docx-note-number docx-note-\d+">\d+</span>','',markup);plain=re.sub('<[^>]+>','',plain_markup.replace('</p>','\n\n')).strip()
   if not plain:return
   i=len(rows)
   display_title=title
   if number=='327':
    if title.startswith('Разворот '):
     display_title=re.sub(r'^Разворот\s+(\d+).*',r'Разворот #\1',title)
     markup=re.sub(r'^<p class="source-spread">.*?</p>','',markup,count=1)
    markup=re.sub(r'<p class="source-spread">Разворот\s+(\d+)[^<]*</p>',r'<p class="source-spread">Разворот #\1</p>',markup)
   if number=='327':
    markup=markup.replace('Ниведиты</span></p><p><span class="docx-indigo">о</span>','Ниведиты</span> <span class="docx-indigo">о</span>')
    plain=plain.replace('Ниведиты\n\nо','Ниведиты о')
   rows.append({'title':display_title,'displayTitle':display_title,'tocTitle':display_title,'omitFromReader':number=='327' and i<2,'tocTitleExact':True,'section':True,'navLabel':str(i+1),'url':f'archive-notebook:{number}:{i}','text':html.unescape(plain),'html':markup,'notes':[notes[n] for n in dict.fromkeys(record_notes)],'spread':spread});current=[];record_notes=[]
  for child in body:
   if child.tag not in (W+'p',W+'tbl'):continue
   t=text(child).strip()
   if not started:
    if not t.startswith('Разворот '):continue
    started=True
   if re.match(r'^Разворот\s+\d',t):
    if number=='327' and not dated:flush();title=t.rstrip('.')
    spread=t
    current.append('<p class="source-spread">'+esc(t)+'</p>');continue
   if DATE.match(t):
    # Initial sourced quotation in the aphorism book is not a date heading for the whole section.
    if number=='278' or t.startswith('25/2') or dated:
     current=[part for part in current if part]
     pending=[]
     while current and (current[-1].startswith('<p class="source-spread">') or re.sub('<[^>]+>','',current[-1]).startswith('[Списано')):
      pending.insert(0,current.pop())
     flush();current=pending;title=DATE.match(t)[0].strip(' .');dated=True
   if re.fullmatch(r'[-–—_\s]{3,}',t):
    if number!='327':current.append('<hr class="notebook-rule">')
    continue
   if child.tag==W+'tbl':
    table='<table class="source-table"><tbody>'
    for tr in child.findall(W+'tr'):
     table+='<tr>'
     for tc in tr.findall(W+'tc'):
      table+='<td>'
      for p in tc.findall(W+'p'):
       before=len(used);table+=paragraph(p,notes,used,number=='327');record_notes.extend(used[before:])
      table+='</td>'
     table+='</tr>'
    current.append(table+'</tbody></table>')
   else:
    before=len(used);current.append(paragraph(child,notes,used,number=='327'));record_notes.extend(used[before:])
  flush()
  expected=[r.get(W+'id') for r in body.iter(W+'footnoteReference')]
  assert collections.Counter(expected)==collections.Counter(used),'Lost footnotes'
  (DIST/'data'/f'{BOOK_IDS[number]}.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')))
  target=DIST/'assets/notebooks'/f'{number}.docx';target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
  shutil.copy2(path,ROOT/'sources/notebooks'/path.name)
  info={'archiveNumber':number,'forumNumber':meta['Z'],'museumFile':('181' if number=='327' else '236'),'date':meta['J'],'spreads':69 if number=='327' else 66,'languages':meta['U'],'description':meta['I'],'sourceDescription':meta['W'],'edition':'01.01.2026','editor':'А. В. Владимиров','transcription':'Общественная группа «Тетради Урусвати» (А. Люфт)','pdf':'https://roerichsmuseum.website.yandexcloud.net/EIR/EIR-'+('181' if number=='327' else '236')+'.pdf','docx':f'assets/notebooks/{number}.docx','records':len(rows),'notes':len(used),'colors':dict(colors)}
  if number=='327':info['forum']='https://urusvati.group/viewtopic.php?t=287'
  if number=='327':info['editorial']=[
   'Вставки в тексте курсивом, в том числе взятые в круглые скобки, являются комментариями или дополнением Е.И.Рерих; некоторые из таких дополнений или пометок Е.И.Рерих в оригинале выполнены чернилами красного цвета.',
   'Примечания и дополнения, выражающие нашу точку зрения, отмечены – А.В. Дополнения или вставки, с очевидностью и бесспорностью следующие из контекста, взяты в квадратные скобки, а выражающие наше мнение, взяты в наклонные скобки.'
  ]
  return {'id':BOOK_IDS[number],'title':f'Тетрадь № {number}'+(' · Космическое право' if number=='327' else ' · Записи бесед с Учителем'),'kind':'archive-notebook','group':'archive','startIndex':1 if number=='278' else 2,'archive':info}
def main():
 root=next(Path('/Users/stanislavbaryshnikov/Yandex.Disk.localized/Загрузки').glob('ТЕТРАДИ УРУСВАТИ*'));root=next(root.glob('03.*'))
 meta=read_catalog(next(root.glob('СВОД*.xlsx')))
 imported=[import_doc(next((root/'2026.01.02 (14)').glob('Тетр. '+number+' *.docx')),number,meta[number]) for number in ['278','327']]
 catalog=json.loads((DIST/'catalog.json').read_text());catalog=[x for x in catalog if x.get('kind')!='archive-notebook']+imported
 (DIST/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')))
 (ROOT/'sources/notebooks/import-report.json').write_text(json.dumps(imported,ensure_ascii=False,indent=2))
 print(json.dumps([b['archive'] for b in imported],ensure_ascii=False,indent=2))
if __name__=='__main__':main()
