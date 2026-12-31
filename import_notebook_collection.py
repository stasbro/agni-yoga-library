"""Import the supplied collection, retaining OOXML text, notes, images and source order.

Original documents and previously published notebook URLs are never rewritten.
"""
import collections
import hashlib
import html
import json
import re
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as E

from import_archive_notebooks import W, R

ROOT=Path(__file__).resolve().parent
DIST=ROOT/'dist'
PAGE=re.compile(r'^(Разворот|Страница|Страницы|Лист)\s+(\d+[а-яa-z]*(?:\s*[-–—]\s*\d+[а-яa-z]*)?)(?=[.\s(]|$)',re.I)
NUMBER=re.compile(r'^Тетр\.\s*(\d+(?:\.\d+)?[а-я]?(?:\d+)?)')
S='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
V='{urn:schemas-microsoft-com:vml}'
TRANSLIT=str.maketrans({'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ж':'zh','з':'z','и':'i','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh','щ':'sch','ы':'y','э':'e','ю':'yu','я':'ya'})
DATE_OVERRIDES={
    '2':('1924; 1937; 1942',False,'В сводном каталоге — только 1924 г.; в навигации перечислены годы из имени файла без утверждения непрерывной записи.'),
    '208':('1953–1954',False,'В сводном каталоге — 1952–1954; использована датировка имени файла и заглавия публикации DOCX: 1953–1954.'),
    '245':('1949–1950 · датировки источников расходятся',True,'В каталоге обратный диапазон 08.07.1950–26.09.1949; в имени файла — 08.07.1950–26.09.1950, в DOCX — 08.07.1949–26.09.1950. Точные даты не утверждаются.'),
    '363':('1929–1949',True,'В имени файла и заглавии публикации — 1929–1949; в сводном каталоге и строке оцифровки — 19.10.1929–15.12.1945. Расхождение требует сверки.')
}

def natural(value):
    return tuple((0,int(t)) if t.isdigit() else (1,t) for t in re.split(r'(\d+)',value) if t)

def plain(node):
    return ''.join(n.text or '' for n in node.iter(W+'t'))

def normalized_number(value):
    return format(float(value),'.10g') if re.fullmatch(r'\d+(?:\.\d+)?',value or '') else value

def inventory(path):
    with zipfile.ZipFile(path) as z:
        strings=[''.join(n.text or '' for n in x.iter(S+'t')) for x in E.fromstring(z.read('xl/sharedStrings.xml'))]
        result={}
        for row in E.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(S+'row'):
            values={}
            for cell in row:
                v=cell.find(S+'v');value=v.text if v is not None else ''
                values[re.sub(r'\d','',cell.get('r',''))]=strings[int(value)] if cell.get('t')=='s' and value else value
            number=normalized_number(values.get('H',''))
            if number:result[number]=values
        return result


class Importer:
    def __init__(self, path, number):
        self.path=path;self.number=number;self.z=zipfile.ZipFile(path)
        self.body=E.fromstring(self.z.read('word/document.xml')).find(W+'body')
        self.notes={};self.used=[];self.images=[];self.colors=set();self.warnings=[]
        self.rels={r.get('Id'):r.get('Target') for r in E.fromstring(self.z.read('word/_rels/document.xml.rels')) if r.get('TargetMode')!='External'}
        self.note_rels={}
        if 'word/_rels/footnotes.xml.rels' in self.z.namelist():
            self.note_rels={r.get('Id'):r.get('Target') for r in E.fromstring(self.z.read('word/_rels/footnotes.xml.rels')) if r.get('TargetMode')!='External'}
        if 'word/footnotes.xml' in self.z.namelist():
            for note in E.fromstring(self.z.read('word/footnotes.xml')):
                nid=note.get(W+'id')
                if int(nid)<=0:continue
                self.notes[nid]={'id':'docx-'+nid,'number':nid,'numbered':True,'label':'Примечание '+nid,'text':'\n\n'.join(plain(p) for p in note.findall(W+'p')),'html':''.join(self.block(p,self.note_rels) for p in note if p.tag in (W+'p',W+'tbl'))}

    def picture(self, node, rels):
        rid=node.get(R+'embed') or node.get(R+'id');target=rels.get(rid,'')
        if not target:return ''
        member='word/'+target
        if member not in self.z.namelist():
            self.warnings.append('Не найдено вложение '+target);return ''
        data=self.z.read(member);suffix=Path(target).suffix.lower()
        if suffix not in ('.png','.jpg','.jpeg','.gif','.webp','.bmp','.tif','.tiff'):
            raise ValueError('Unsupported source image: '+target)
        # TIFF/BMP are converted for browser support; source DOCX remains byte-identical.
        if suffix in ('.tif','.tiff','.bmp'):
            from PIL import Image
            from io import BytesIO
            image=Image.open(BytesIO(data));output=BytesIO();image.save(output,format='PNG');data=output.getvalue();suffix='.png'
        name=hashlib.sha256(data).hexdigest()[:20]+suffix
        directory=DIST/'assets/notebooks/images'/self.number;directory.mkdir(parents=True,exist_ok=True)
        (directory/name).write_bytes(data);src=f'assets/notebooks/images/{self.number}/{name}';self.images.append(src)
        return '<img class="source-image" src="'+src+'" alt="Иллюстрация из тетради № '+self.number+'" loading="lazy">'

    def block(self, node, rels=None):
        rels=self.rels if rels is None else rels
        if node.tag==W+'tbl':
            return '<table class="source-table"><tbody>'+''.join('<tr>'+''.join('<td>'+''.join(self.block(p,rels) for p in cell if p.tag in (W+'p',W+'tbl'))+'</td>' for cell in tr.findall(W+'tc'))+'</tr>' for tr in node.findall(W+'tr'))+'</tbody></table>'
        parts=[]
        for run in node.iter(W+'r'):
            value=[]
            for child in run:
                if child.tag==W+'t':value.append(html.escape(child.text or '',quote=False))
                elif child.tag in (W+'br',W+'cr'):value.append('<br>')
                elif child.tag==W+'tab':value.append('\t')
                elif child.tag==W+'footnoteReference':
                    nid=child.get(W+'id');assert nid in self.notes,(self.number,nid);self.used.append(nid)
                    value.append(f'<span class="docx-note-ref docx-note-number docx-note-{nid}">{nid}</span>')
                elif child.tag in (W+'drawing',W+'pict'):
                    for picture in list(child.iter(A+'blip'))+list(child.iter(V+'imagedata')):value.append(self.picture(picture,rels))
            value=''.join(value);prop=run.find(W+'rPr')
            if not value:continue
            if prop is not None:
                for key,tag in [('i','em'),('b','strong'),('u','u')]:
                    mark=prop.find(W+key)
                    if mark is not None and mark.get(W+'val') not in ('0','false','none'):value=f'<{tag}>'+value+f'</{tag}>'
                mark=prop.find(W+'strike')
                if mark is not None and mark.get(W+'val') not in ('0','false'):value='<span class="docx-strike">'+value+'</span>'
                color=prop.find(W+'color');color=color.get(W+'val','').upper() if color is not None else ''
                if re.fullmatch('[0-9A-F]{6}',color) and color not in ('000000','333333','212529'):
                    self.colors.add(color);value='<span class="docx-color-'+color.lower()+'">'+value+'</span>'
                vert=prop.find(W+'vertAlign')
                if vert is not None and vert.get(W+'val') in ('subscript','superscript'):value='<span class="source-'+vert.get(W+'val')+'">'+value+'</span>'
                highlight=prop.find(W+'highlight')
                if highlight is not None and highlight.get(W+'val')=='cyan':value='<span class="docx-cyan">'+value+'</span>'
            parts.append(value)
        return '<p>'+''.join(parts)+'</p>' if parts else ''

    def read(self):
        rows=[];markup=[];texts=[];refs=[];heading='Сведения об источнике';slug='intro-source';nav='Источник';sequences=collections.Counter()
        blocks=[b for b in self.body if b.tag in (W+'p',W+'tbl')]
        numbered=any(PAGE.match(plain(b).strip()) for b in blocks)
        if not numbered:heading='Текст тетради';slug='intro-1';nav='1'
        def flush():
            if not markup:return
            text='\n\n'.join(texts).strip()
            rows.append({'title':heading,'displayTitle':heading,'tocTitle':next((s.strip()[:180] for s in texts if len(s.strip())>30 and not PAGE.match(s.strip())),heading),'tocTitleExact':True,'section':True,'navLabel':nav,'pageSlug':slug,'readingOrder':len(rows),'sourceOrder':len(rows),'url':f'archive-notebook:{self.number}:{len(rows)}','text':text,'html':''.join(markup),'notes':[self.notes[n] for n in dict.fromkeys(refs)]})
            markup.clear();texts.clear();refs.clear()
        for b in blocks:
            t=plain(b);match=PAGE.match(t.strip())
            if match:
                flush();label=re.sub(r'\s*[-–—]\s*','–',match[2]);nav=label;heading=('Разворот' if match[1].lower()=='разворот' else 'Лист' if match[1].lower()=='лист' else 'Страница')+' № '+label
                base='intro-'+label.split('–')[0].lower().translate(TRANSLIT);sequences[base]+=1;slug=base+('-'+str(sequences[base]) if sequences[base]>1 else '')
            if re.fullmatch(r'[-–—_\s]*',t) and not list(b.iter(W+'drawing')) and not list(b.iter(W+'pict')):continue
            before=len(self.used);part=self.block(b);refs.extend(self.used[before:]);texts.append(t)
            # Source page heading is shown once by the reader; preserve any heading caption.
            if match:
                caption=t.strip()[match.end():].lstrip('. ')
                if len(self.used)==before and '<img ' not in part:
                    part='<p class="source-spread">'+html.escape(caption)+'</p>' if caption else ''
            markup.append(part)
        flush()
        expected=collections.Counter(n.get(W+'id') for n in self.body.iter(W+'footnoteReference'))
        assert expected==collections.Counter(self.used),(self.number,'Lost native footnote anchors')
        expected_text=''.join(plain(b) for b in blocks if not re.fullmatch(r'[-–—_\s]*',plain(b)))
        compact=lambda s:re.sub(r'\s+','',s)
        assert compact(expected_text)==compact(''.join(row['text'] for row in rows)),(self.number,'Lost source text')
        rendered=collections.Counter(n for row in rows for n in re.findall(r'docx-note-(\d+)"',row['html']))
        assert expected==rendered,(self.number,'Lost rendered footnote anchors')
        assert rows,(self.number,'Empty import')
        if any(b.tag==W+'sdt' and plain(b).strip() for b in self.body):raise ValueError('Unparsed content control '+self.number)
        return rows


def main():
    directory=next(ROOT.parent.glob('ТЕТРАДИ*/03.*/2026.01.02 (14)'))
    metadata=inventory(next(directory.glob('СВОД*.xlsx')))
    catalog=json.loads((DIST/'catalog.json').read_text());existing={b['archive']['archiveNumber']:b for b in catalog if b.get('kind')=='archive-notebook'}
    next_id=max(b['id'] for b in catalog)+1;report=[];all_colors=set()
    files=sorted(((NUMBER.match(p.name)[1],p) for p in directory.glob('Тетр.*.docx')),key=lambda pair:natural(pair[0]))
    for number,path in files:
        if number in existing:continue
        meta=metadata.get(number)
        if number=='256.1а':
            meta={**metadata['176'],'H':number,'J':'09.05.1950–10.05.1950','I':'Фрагмент из тетради № 176, автограф','Z':'58'}
        assert meta,(number,'No inventory match')
        importer=Importer(path,number);rows=importer.read();all_colors.update(importer.colors)
        rels=E.fromstring(importer.z.read('word/_rels/document.xml.rels'));links=[r.get('Target','') for r in rels if r.get('TargetMode')=='External']
        fulltext='\n'.join(plain(b) for b in importer.body)
        pdfs=[u for u in links+re.findall(r'https?://[^\s<>]+',fulltext) if re.fullmatch(r'https?://(?:roerichsmuseum\.website\.yandexcloud\.net/EIR/|roerichsmuseum\.ru/images/PDF/AV/EIR/)EIR-[\d.]+\.pdf',u)]
        token=re.search(r'\(-?\d+[а-я]?-(\d+(?:\.\d+)?[а-я]?)\)',path.name)
        museum=token[1] if token else str(meta.get('M',''))
        pdf=pdfs[0] if pdfs else ('https://roerichsmuseum.website.yandexcloud.net/EIR/EIR-'+museum.zfill(3)+'.pdf' if museum else '')
        forum=next((u for u in links if re.fullmatch(r'https://urusvati\.group/viewtopic\.php\?t=\d+',u)),None)
        date=meta.get('J') or 'Без даты';date=re.sub(r'\s*[-–—\xad]\s*(?!е\b|го\b)', '–', date)
        edition=re.findall(r'\d{2}\.\d{2}\.\d{4}',path.name)[-1]
        notices=list(importer.warnings)
        if number=='256.1а':notices.append('Фрагмент тетради № 176. Дата 09.05.1950–10.05.1950 взята из имени файла, а не из общей датировки тетради № 176 в каталоге.')
        if pdfs and museum and pdf.rsplit('EIR-',1)[-1][:-4].lstrip('0')!=museum.lstrip('0'):
            notices.append('В исходном DOCX ссылка на PDF '+pdf+' расходится с музейным номером '+museum+' в имени файла. Ссылка оставлена без изменения; требуется сверка со сканом.')
        if not pdfs:notices.append('Адрес PDF восстановлен по музейному номеру из имени файла; доступность скана требует отдельной проверки.')
        info={'archiveNumber':number,'forumNumber':meta.get('Z',''),'museumFile':museum,'date':date,'spreads':int(float(meta.get('L') or 0)),'languages':meta.get('U',''),'description':meta.get('I',''),'sourceDescription':meta.get('W',''),'sourceType':meta.get('T','автограф'),'edition':edition,'editor':'А. В. Владимиров','transcription':'Оцифровка — сведения в исходном документе','pdf':pdf,'docx':f'assets/notebooks/{number}.docx','records':len(rows),'notes':len(importer.used),'layout':'spreads','preserveSourceOrder':True,'firstPart':rows[1]['pageSlug'] if len(rows)>1 and rows[0]['pageSlug']=='intro-source' else rows[0]['pageSlug'],'extent':str(len(rows)-(rows[0]['pageSlug']=='intro-source'))+' страниц чтения','sourceFile':path.name,'sourceSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'sourceNotice':' '.join(notices)}
        if number in DATE_OVERRIDES:
            date,uncertain,notice=DATE_OVERRIDES[number]
            info.update(catalogDate=info['date'],date=date,dateUncertain=uncertain)
            notices.append(notice);info['sourceNotice']=' '.join(notices)
        if forum:info['forum']=forum
        book={'id':next_id,'title':'Тетрадь № '+number,'kind':'archive-notebook','group':'archive','startIndex':1 if len(rows)>1 and rows[0]['pageSlug']=='intro-source' else 0,'archive':info}
        (DIST/'data'/f'{next_id}.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')))
        shutil.copy2(path,DIST/'assets/notebooks'/f'{number}.docx');catalog.append(book);existing[number]=book;next_id+=1
        report.append({'number':number,'id':book['id'],'pages':len(rows),'notes':len(importer.used),'images':len(importer.images),'warnings':notices})
        if len(report)%25==0:print('Imported',len(report),flush=True)
        importer.z.close()
    if not report:
        print('All',len(existing),'notebooks are already imported');return
    # Each source colour has a bounded allowlisted CSS class; dark colours are lifted in dark mode.
    css=[]
    for color in sorted(all_colors):
        rgb=[int(color[i:i+2],16) for i in (0,2,4)];dark=''.join(f'{round(c+(255-c)*.48):02x}' for c in rgb)
        css.append(f'.docx-color-{color.lower()}{{color:#{color}}}body.dark .docx-color-{color.lower()}{{color:#{dark}}}')
    (DIST/'notebook-colors.css').write_text('\n'.join(css)+'\n')
    (DIST/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')))
    (ROOT/'NOTEBOOK_COLLECTION_AUDIT.json').write_text(json.dumps({'sourceDocuments':len(files),'added':report,'totalNotebooks':len(existing)},ensure_ascii=False,indent=2))
    print('Finished:',len(report),'added;',len(existing),'total notebooks;',sum(r['notes'] for r in report),'native footnotes',flush=True)


if __name__=='__main__':main()
