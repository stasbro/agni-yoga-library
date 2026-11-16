"""Import the first Mahatma Letters volume from the selected library."""
from pathlib import Path
import json,re
from import_library import content
from import_teaching import blocks,scrub,plain,safe
from typography import typograph
ROOT=Path(__file__).resolve().parent/'dist';SOURCE=Path('/tmp/ay-mahatma-sources')
MONTHS='января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря'
def main():
 links=json.loads(Path('/tmp/ay-mahatma-links.json').read_text());rows=[]
 for path,label in links:
  bs=list(blocks(content((SOURCE/(path.rsplit('/',1)[-1]+'.html')).read_text())));title=plain(scrub(next(b for b in bs if b.tag=='h2')));body=[];paragraphs=[];started=False
  for b in bs:
   if not started:
    if b.tag=='h2':started=True
    continue
   node=scrub(b);t=plain(node)
   if b.tag in ['h2','h3'] and re.match(r'^(?:Примечани|Комментарии|Словарь|Приложени)',t,re.I):break
   if not t or node.tag=='hr':continue
   if node.tag not in ['p','h3','h4']:continue
   t=typograph(t);body.append(t);text=safe(node).strip();text=re.sub(r'[ \t]+([,.;:!?])',r'\1',text)
   paragraphs.append('<p>'+('<strong>'+text+'</strong>' if node.tag in ['h3','h4'] else text)+'</p>')
  assert body,path
  row={'title':typograph(title),'text':'\n\n'.join(body),'html':''.join(paragraphs),'url':'/letters/mahatma/'+path.rsplit('/',1)[-1],'source':'https://roerich-lib.ru'+path}
  if title.lower()=='предисловие':row.update(section=True,intro=True,displayTitle='Предисловие',navLabel='Предисловие',tocTitle='Предисловие',tocTitleExact=True)
  else:
   match=re.match(r'^Письмо\s+(\d+)(?:\s+([абвгдa-zс])(?=[.\s,]|$))?',title,re.I);assert match,title
   number=match[1]+(match[2] or '');rest=title[match.end():].strip(' .,');date=''
   dated=re.search(r'\b(\d{1,2})\s+('+MONTHS+r')\s*,?\s*(\d{4})\b',rest,re.I)
   if dated:
    date=f'{int(dated[1])} {dated[2].lower()}, {dated[3]}';rest=(rest[:dated.start()]+rest[dated.end():]).strip(' ,.')
    rest=re.sub(r'\s*г\.?$','',rest).strip(' ,.')
   else:
    dated=re.search(r'(?:[А-ЯЁа-яё]+\s+)?\b18\d{2}(?:[-–]18\d{2})?(?:\s*г\.?г?\.?)?',rest)
    if dated:date=dated[0].strip(' .');rest=(rest[:dated.start()]+rest[dated.end():]).strip(' ,.')
   row.update(letter=True,number=number,letterNumber=number,date=typograph(date),correspondents=typograph(rest),tocTitle=typograph(rest+(' · '+date if date else '')),tocTitleExact=True,navLabel=number)
  rows.append(row)
 from format_mahatma import format_rows
 format_rows(rows)
 assert len(rows)==174
 assert {int(re.match(r'\d+',r['number'])[0]) for r in rows if r.get('number')}==set(range(1,161))
 (ROOT/'data/83.json').write_text(json.dumps(rows,ensure_ascii=False));catalog=json.loads((ROOT/'catalog.json').read_text());catalog=[b for b in catalog if b['id']!=83]
 book={'id':83,'title':'Письма Махатм. Том I. «Чаша Востока»','shortTitle':'Том I. «Чаша Востока»','homeLabel':typograph('Том I, «Чаша Востока», 1880–1884 гг.'),'url':'https://roerich-lib.ru/index.php/pisma-makhatm','count':len(rows),'group':'mahatma','kind':'mahatma','edition':'roerich-lib-mahatma'}
 pos=next((i for i,b in enumerate(catalog) if b.get('group')=='additional'),len(catalog));catalog.insert(pos,book);(ROOT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False));print('Imported',len(rows)-1,'letters + preface; numbers 1–160 with source subletters')
if __name__=='__main__':main()
