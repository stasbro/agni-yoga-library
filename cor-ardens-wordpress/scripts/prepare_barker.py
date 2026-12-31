"""Prepare the supplied RuLit text and the continuation from the local FB2."""
import sys,re,json,html
from pathlib import Path
from xml.etree import ElementTree as ET
src=Path(sys.argv[1]).read_bytes()
try:text=src.decode('utf-8-sig')
except UnicodeDecodeError:text=src.decode('cp1251')
a=[s.strip() for s in text.splitlines() if s.strip()]
b=[''.join(p.itertext()).strip() for p in ET.parse(sys.argv[2]).findall('.//{*}body//{*}p')]
def headings(lines):
    return {int(m[1]):i for i,s in enumerate(lines) if (m:=re.fullmatch(r'Письмо(\d+)\.?',s.replace(' ','')))}
x,y=headings(a),headings(b)
assert list(x)==list(range(1,30)) and list(y)==list(range(1,51))
assert a[x[29]+1].upper()==b[y[29]+1] and 'стенограф' in b[y[29]+3]
out=[]
def page(title,lines):
    content=''.join('<p>'+html.escape(s,quote=False)+'</p>\n' for s in lines if s)
    out.append(dict(part=1,order=len(out)+1,title=title,content=content,notes=[]))
assert a[14]=='От редакции' and a[45].startswith('Предисловие')
page('От редакции',a[:15])
page('Предисловие Е. Писаревой',a[15:45])
page('Предисловие автора',a[45:x[1]-1])
for n in range(1,51):
    lines,positions=(a,x) if n<29 else (b,y)
    i=positions[n]
    last=positions.get(n+1,b.index('?????????????????'))
    page('Письмо '+str(n),lines[i+1:last])
page('Е. Писарева',b[b.index('?????????????????')+1:])
assert all(e['content'] for e in out)
notes=json.loads(Path(__file__).with_name('barker-notes.json').read_text())
for number,(order,source,text) in enumerate(notes,1):
    item=out[order-1]
    token=f'[{number}]'
    assert item['content'].count(token)==1
    ref=f'<span class="docx-note-ref docx-note-{number}">{token}</span>'
    item['content']=re.sub(re.escape(token)+r'(,?)(?=[А-Яа-яЁё—])',token+r'\1 ',item['content']).replace(token,ref)
    item.setdefault('notes',[]).append(dict(id=f'docx-{number}',label=f'Примечание {number}',number=number,text=text,
        source=f'https://www.rulit.me/books/pisma-zhivogo-usopshego-read-238572-{source}.html'))
(Path(__file__).resolve().parents[1]/'runtime/import/barker.json').write_text(json.dumps(out,ensure_ascii=False))
print(len(out))
