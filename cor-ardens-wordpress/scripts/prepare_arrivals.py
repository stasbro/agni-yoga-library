from pathlib import Path
from zipfile import ZipFile
import re,collections,xml.etree.ElementTree as E
D=Path.home()/'Downloads'
def xml(s):
 r=E.fromstring(s)
 for e in r.iter():
  e.tag=e.tag.split('}')[-1]
  e.attrib={k.split('}')[-1]:v for k,v in e.attrib.items()}
 return r
def txt(e):return ' '.join(''.join(e.itertext()).split())
import json,base64,html,posixpath
from html import escape as esc
root=Path(__file__).resolve().parents[1]
out=root/'runtime/import/arrivals'
assets=root/'wp-content/themes/cor-ardens/assets/arrivals'
assets.mkdir(exist_ok=True)
rom='I II III IV V VI VII VIII IX'.split()
books={}
def img(name,data,inline=False):
    assert re.fullmatch('[a-zA-Z0-9_.-]+',name)
    (assets/name).write_bytes(data)
    cls='inline-sign' if inline else 'illustration'
    return f'<img src="/wp-content/themes/cor-ardens/assets/arrivals/{name}" alt="" class="{cls}">'
class Book:
    def __init__(self,key,title,group):
        self.key=key
        self.pages=[]
        books[key]=dict(title=title,group=group,pages=self.pages)
        self.title='Об издании'
        self.parts=[]
        self.notes={}
        self.count=0
    def flush(self,title):
        if self.parts and re.sub(r'<[^>]+>|[_\s]+','',''.join(self.parts)):
            self.pages.append(dict(title=self.title,content='\n'.join(self.parts),notes=list(self.notes.values())))
        self.title=title
        self.parts=[];self.notes={};self.count=0
    def add(self,s):
        if not s.strip():return
        self.count+=len(s)
        self.parts.append(s)
    def note(self,n,body):
        assert body.strip(),(self.key,n)
        self.notes[str(n)]=dict(id='docx-'+str(n),label='Примечание '+str(n),number=str(n),html=body)
        return f'<span class="docx-note-ref docx-note-{n}">[{n}]</span>'
    def check(self):
        if self.count>13500:
            self.flush(self.title.split(' · стр.')[0]+' · стр. '+str(len(self.pages)+1))
    def end(self):
        self.flush('')
        for i,p in enumerate(self.pages,1):
            it=iter(range(1,100000))
            p['content']=re.sub('<p>',lambda m:f'<p id="ayl-{self.key}-{i}-{next(it)}">',p['content'])
        print(self.key,len(self.pages),sum(len(p['notes']) for p in self.pages),flush=True)
def para(s):return '<p>'+s+'</p>' if s.strip() else ''
def rich(e,ref=None):
    tag=e.tag
    if tag=='br':return '<br>'
    if tag=='img':return ''
    if tag=='a' and ref:
        v=ref(e)
        if v is not None:return v
    v=esc(e.text or '')+''.join(rich(c,ref)+esc(c.tail or '') for c in e)
    if tag in ('table','tr','th','td','li','ul','ol','em','strong','b','i','sup','sub','blockquote','p','dl','dd','dt'):
        return f'<{tag}>{v}</{tag}>' if v.strip() else ''
    if tag in ('emphasis','strong'):return '<em>'+v+'</em>'
    if tag in ('h1','h2','h3','h4','h5','h6','subtitle'):return para('<strong>'+v+'</strong>') if v.strip() else ''
    if tag in ('v','text-author'):return para(v)
    return v
def doctrine(f):
    v,part=map(int,re.findall('[12]|3',f.stem))
    key=f'taynaya-doktrina-{v}-{part}'
    b=Book(key,'Тайная доктрина. Том '+rom[v-1]+'. Часть '+rom[part-1],'doctrine')
    z=ZipFile(f)
    rels=lambda name:{e.get('Id'):e.get('Target') for e in xml(z.read('word/_rels/'+name+'.xml.rels'))}
    media=rels('document');foot=rels('footnotes') if 'word/_rels/footnotes.xml.rels' in z.namelist() else {}
    syms={'F06F':'□','F068':'♒','F0B7':'·','F0BD':'⏐','F04A':'ϑ','F02A':'∗'}
    def render(e,rels):
        t=e.tag
        if t=='t':return esc(e.text or '')
        if t in ('tab','br'):return ' ' if t=='tab' else '<br>'
        if t=='sym':return syms[e.get('char')]
        if t=='footnoteReference':return b.note(e.get('id'),notes[e.get('id')])
        if t in ('blip','imagedata'):
            path=rels[e.get('embed') or e.get('id')]
            if path.endswith('.wmf'):return {'image5.wmf':'⁷⁄₇','image7.wmf':'¹¹³⁄₂','image8.wmf':'÷'}[Path(path).name]
            data=z.read('word/'+path)
            inline=path.endswith('png') and int.from_bytes(data[20:24],'big')<=90
            return img(key+'-'+Path(path).name,data,inline)
        if t.endswith('Pr') or t in ('del','instrText','fallback','Fallback'):return ''
        v=''.join(render(c,rels) for c in e)
        if not v.strip():return v
        if t=='r':
            for style,tag in [('i','em'),('b','strong')]:
                prop=e.find('rPr/'+style)
                if prop is not None and prop.get('val')!='0':v=f'<{tag}>{v}</{tag}>'
            vert=e.find('rPr/vertAlign')
            if vert is not None and 'docx-note-ref' not in v:
                sub='sub' if vert.get('val')=='subscript' else 'sup'
                v=f'<{sub}>{v}</{sub}>'
        if t=='p':return para(v)
        if t in ['tbl','tr','tc']:
            tag={'tbl':'table','tr':'tr','tc':'td'}[t]
            return f'<{tag}>{v}</{tag}>'
        return v
    notes={e.get('id'):render(e,foot) for e in xml(z.read('word/footnotes.xml')) if not e.get('type')}
    for e in xml(z.read('word/document.xml')).find('body'):
        t=txt(e);style=e.find('pPr/pStyle')
        heading=style is not None and style.get('val') in ('1','2','3','4') and t
        if heading and b.count>850:b.flush(t[:105])
        elif not heading:b.check()
        v=render(e,media)
        if heading:v=v.replace('<p>','<p><strong>',1).replace('</p>','</strong></p>',1)
        b.add(v)
    b.end()
    assert len(notes)==sum(len(p['notes']) for p in b.pages)
def fiction():
    r=xml(next(D.glob('Антарова* (1)/*.fb2')).read_bytes())
    images={e.get('id'):base64.b64decode(e.text) for e in r.findall('binary')}
    (assets/'lives.jpg').write_bytes(images['cover.jpg'])
    notes={x.get('id'):''.join(rich(e) for e in x if e.tag!='title') for x in r.findall("body[@name='notes']/section")}
    def ref(e):
        k=e.get('href','').lstrip('#')
        if k in notes:return b.note(re.search(r'\d+',k)[0],notes[k])
    def section(sec):
        h=sec.find('title')
        if h is not None:
            title=' · '.join(txt(e) for e in h if txt(e))
            b.flush(title[:100]);b.add(para('<strong>'+esc(title)+'</strong>'))
        for e in sec:
            if e.tag=='title':continue
            if e.tag=='section':section(e)
            elif e.tag=='image':
                name=e.get('href').lstrip('#')
                if name!='cover.jpg':b.add(img('lives-'+name,images[name]))
            else:b.check();b.add(rich(e,ref))
    sec=r.find('body').findall('section')
    groups=[]
    for n,x in enumerate(sec[2:6],1):
        if n<3:
            for j,sub in enumerate(x.findall('section'),1):groups.append((f'Часть {rom[n-1]}. Том {j}',sub))
        else:groups.append(('Часть '+rom[n-1],x))
    for i,(title,sub) in enumerate(groups,1):
        b=Book('dve-zhizni-'+str(i),'Две жизни. '+title,'lives')
        if i==1:
            section(sec[0]);b.add(para('<strong>Об авторе</strong>'))
            for para_el in list(sec[1])[1:]:b.add(rich(para_el,ref))
        if sub.find('section') is not None and len(sub)>1 and sub[1].tag=='section':sub.remove(sub.find('title'))
        section(sub)
        if i==len(groups):section(sec[-1])
        b.end()
    b=Book('posvyashchenie','Посвящение','haich')
    r=xml(next(D.glob('posvyashchenie*fb2')).read_bytes())
    for i,e in enumerate(r.findall('body/section/p')):
        t=txt(e)
        if (i in [4,6,12] or re.match(r'^\d+\. ',t)) and len(t)<160:
            if i>4:b.flush(t)
            b.add(para('<strong>'+esc(t)+'</strong>'))
        else:b.check();b.add(rich(e))
    b.end()

def spine(z):
    opf=next(i for i in z.namelist() if i.endswith('.opf'))
    package=xml(z.read(opf))
    files={e.get('id'):posixpath.join(posixpath.dirname(opf),e.get('href')) for e in package.findall('manifest/item')}
    for e in package.findall('spine/itemref'):
        doc=xml(z.read(files[e.get('idref')]).replace(b'&nbsp;',' '.encode()))
        yield from doc.find('body')

def symphony():
    for i in range(1,4):
        z=ZipFile(D/f'simf-aj-{i}.epub')
        if i==1:(assets/'symphony.png').write_bytes(z.read('OEBPS/Images/image1.png'))
        b=Book(f'simfoniya-agni-yogi-{i}','Симфония Агни Йоги. Том '+rom[i-1],'symphony')
        section=''
        for e in spine(z):
            if not txt(e):continue
            if e.tag in ('h2','h3'):
                if e.tag=='h2':section=txt(e)
                title=section+(' · '+txt(e) if e.tag=='h3' else '')
                if b.count>360:b.flush(title[:112])
                elif b.title=='Об издании':b.title=title
            else:b.check()
            b.add(rich(e))
        b.end()

def letters(idx):
    roman=rom[idx-1]
    z=ZipFile(out/('eir-'+roman.lower()+'.epub'))
    a=list(spine(z))
    notes={e.get('id'):rich(e.find('dd')) for e in a if e.tag=='dl' and e.find('dd') is not None}
    b=Book(f'pisma-ei-rerikh-{idx}','Письма Е. И. Рерих. Том '+roman,'letters')
    used=set()
    def ref(e):
        k=e.get('href','').split('#')[-1]
        if k in notes:
            used.add(k)
            return b.note(k.split('_')[-1],notes[k])
    count=0
    def finish(title):
        if idx<=2:
            kept=[]
            for s in b.parts:
                m=re.match(r'^<p>\[(\d+)\]\s*(.*)</p>$',s,re.S)
                if m and m[1] not in b.notes and any('['+m[1]+']' in t for t in kept):
                    marker=b.note(m[1],para(m[2]))
                    kept=[t.replace('['+m[1]+']',marker) for t in kept]
                else:kept.append(s)
            b.parts=kept
        b.flush(title)
    for j,e in enumerate(a):
        t=txt(e)
        if e.tag=='dl' or not t or t in ('Заметки','__________'):continue
        if idx<=2:
            m=re.match(r'^(\d+)\.\s*',t) if e.tag=='h2' or (idx==1 and t.startswith('25. Е.И. Рерих – Ю.Н. Рериху')) else None
        else:m=re.fullmatch(r'(\d{1,3})\.?',t)
        if m:
            count+=1
            finish(('Дополнение · ' if idx==9 and count>304 else '')+'Письмо '+m[1])
            if idx>2:continue
        elif t=='ОТ РЕДАКЦИИ' or t=='Добавление':finish(t.capitalize())
        b.add(rich(e,ref))
    finish('')
    assert count==[171,141,249,172,123,182,228,247,329][idx-1],(idx,count)
    if set(notes)-used:
        for k in notes:
            if k not in used:b.add(para(esc(k.split('_')[-1]))+notes[k])
        b.title='Примечания к тому'
    b.end()
    print('Letters',count,'extra notes',len(notes)-len(used))

if __name__=='__main__':
    for f in sorted(D.glob('td?part?.docx')):doctrine(f)
    for idx in range(1,10):letters(idx)
    fiction()
    symphony()
    assert len(books)==25
    (out/'books.json').write_text(json.dumps(books,ensure_ascii=False))
