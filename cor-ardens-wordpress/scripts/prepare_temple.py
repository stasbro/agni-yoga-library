"""Prepare the supplied Temple EPUB for the local WP reader (DOCX split after lesson 120)."""
from pathlib import Path
from html import escape
import json, re, sys, zipfile
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
z=zipfile.ZipFile(sys.argv[1])
def read(name):
    doc=ET.fromstring(z.read('OPS/'+name))
    for e in doc.iter():
        e.tag=e.tag.split('}')[-1]
    return doc
def plain(e):
    return ' '.join(''.join(e.itertext()).split())
def markup(e):
    inner=escape(e.text or '')+''.join(markup(c)+escape(c.tail or '') for c in e)
    if e.tag=='img':
        src=e.attrib['src']
        assert re.fullmatch(r'images/_?\d+\.png',src),src
        folder=root/'wp-content/themes/cor-ardens/assets/temple'
        folder.mkdir(exist_ok=True)
        (folder/Path(src).name).write_bytes(z.read('OPS/'+src))
        return '<img src="/wp-content/themes/cor-ardens/assets/temple/'+Path(src).name+'" alt="Иллюстрация из книги">'
    if e.tag=='a' and e.get('href'):
        note=notes[e.get('href').split('#')[-1]]
        used[note['id']]=note
        return '<span class="docx-note-ref docx-note-%s">%s</span>'%(note['number'],inner)
    if e.tag in ('em','strong','p') and inner.strip():
        if e.get('class')=='subtitle': inner='<strong>'+inner+'</strong>'
        return '<%s>%s</%s>'%(e.tag,inner,e.tag)
    return inner
notes={}
for el in read('ch2.xhtml').findall('body/span'):
    num=plain(el.find('div'))
    notes[el.get('id')]={'number':num,'id':'docx-'+num,'label':'Примечание '+num,'html':''.join(markup(e) for e in list(el)[1:])}
out=[]
for i,n in enumerate(read('toc.ncx').iter('navPoint'),1):
    used={}
    src=n.find('content').get('src').split('#')[0]
    section=read(src).find('body/span')
    part=1 if i<=131 else 2
    title=plain(n.find('.//text'))
    if title=='*':title='Об издании'
    text=markup(section)
    if i==1:text=text.replace('<p>*</p>','',1)
    if not text.strip():raise ValueError(i)
    out.append(dict(part=part,order=i if part==1 else i-131,title=title,content=text,notes=list(used.values())))
assert len(out)==261 and 'НАСТАВЛЕНИЕ 121' in out[131]['content']
print(len(out),len(notes),sum(len(x['notes']) for x in out),sum(x['content'].count('<img') for x in out))
(root/'runtime/import/temple.json').write_text(json.dumps(out,ensure_ascii=False))
