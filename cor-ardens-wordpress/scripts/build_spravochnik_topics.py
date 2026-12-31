"""Build the topic directory from the authors' actual classified lists, using verified routes."""
from pathlib import Path
from collections import defaultdict
from html import unescape
import json, re, sqlite3
ROOT=Path(__file__).resolve().parents[1]
graph=ROOT/'wp-content/themes/cor-ardens/parts/spravochnik-glossary/navigation'
out=graph/'topics'
out.mkdir(exist_ok=True)
db=next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite'))
c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
groups={'0':'Предварительные сведения'}
for _,_,title in json.loads((graph/'section-toc.json').read_text())['classifier']:
    n,name=title.split('. ',1)
    if n!='9':groups[n]=name
code=re.compile(r'(?<![\w])(?:[1-9]|1[0-7]|6[0-9]|7[0-2])[.*]\d{1,4}(?:\.\d{1,2}\.\d{1,4})?[а-яa-z]?(?::\d+(?:/\d+)?)?(?![\dа-яa-z]|\.\d)',re.I)
def norm(s):
    s=s.lower().replace('*','.').split(':',1)[0]
    return re.sub(r'\d+',lambda m:str(int(m[0])),s)
known=defaultdict(set)
for f in graph.glob('*.json'):
    if not f.stem.isdigit():continue
    for item in json.loads(f.read_text())['paragraphs'].values():
        for href,title,ref in re.findall(r'<a class="sprav-source-link" href="([^"]+)" title="([^"]+)">([^<]+)</a>',item['html']):
            if code.fullmatch(ref):
                known[norm(ref)].add((unescape(href),unescape(title)))
# Range interiors may not occur separately anywhere else; use actual published route + label
# only for the editions whose numeration has previously been validated by the link generator.
booknums={s:i for i,s in enumerate(['zov','ozarenie','obshchina','agni-yoga','bespredelnost-1','bespredelnost-2','ierarkhiya','serdtse','mir-ognennyi-1','mir-ognennyi-2','mir-ognennyi-3','aum','bratstvo'],1)}
for s in ('obshchina','ozarenie'):booknums.pop(s)
booknums.update({f'nadzemnoe-{i}':14 for i in range(1,5)})
booknums.update({f'grani-{1900+i}':i for i in range(61,73)})
direct=defaultdict(set)
for slug,n,path,title in c.execute("""SELECT b.post_name,l.meta_value,m.meta_value,b.post_title FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' JOIN wp_postmeta m ON m.post_id=p.ID AND m.meta_key='_ayl_path' WHERE p.post_type='ayl_page' AND p.post_status='publish' AND b.post_status='publish'"""):
    if slug in booknums and n.isdigit() and re.fullmatch(r'/?books/'+re.escape(slug)+r'/'+re.escape(n)+r'/?',path):
        direct[f'{booknums[slug]}.{int(n)}'].add(('/'+path.strip('/')+'/',title+', § '+n))
def destination(ref):
    k=norm(ref)
    # Different title annotations can point to the same page; require unique destination.
    possible=known.get(k) or direct.get(k) or set()
    return sorted(possible)[0] if len({x[0] for x in possible})==1 else ('','')
def expand(text):
    matches=list(code.finditer(text));i=0
    while i<len(matches):
        a=matches[i]
        if i+1<len(matches):
            b=matches[i+1]
            aa=re.fullmatch(r'(\d+)\.(\d+)',a[0]);bb=re.fullmatch(r'(\d+)\.(\d+)',b[0])
            if aa and bb and aa[1]==bb[1] and int(aa[1]) not in (2,15,16,17) and re.fullmatch(r'\s*(?:[-–—]|\.{2,}|…)\s*',text[a.end():b.start()]) and 0<int(bb[2])-int(aa[2])<=100:
                for n in range(int(aa[2]),int(bb[2])+1):yield f'{aa[1]}.{n:03d}'
                i+=2;continue
        yield a[0];i+=1
topics={};current=None;additional=False;seen_refs=False
for n,body in c.execute("""SELECT cast(l.meta_value AS integer),p.post_content FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' WHERE b.post_name='spravochnik-agni-yogi' AND cast(l.meta_value AS integer) BETWEEN 335 AND 347 ORDER BY cast(l.meta_value AS integer)"""):
    for m in re.finditer(r'<p id="([^"]+)">(.*?)</p>',body,re.S):
        id,t=m[1],unescape(re.sub('<[^>]+>','',m[2])).strip()
        if n==335 and int(id.rsplit('b',1)[1])<139:continue
        if re.match(r'^9\.?\s+ВКЛЮЧЕННЫЕ',t):current=None;break
        head=re.match(r'^(\d+\.\d+)\.?\s+([^\d].*)$',t)
        if head:
            key=head[1];assert key not in topics,key
            current=topics[key]={'id':key,'title':head[2],'group':key.split('.')[0],'page':n,'anchor':id,'materials':{'main':[],'extra':[],'grani':[]},'related':[],'unparsed':[]}
            additional=False;seen_refs=False;continue
        if not current:continue
        if re.match(r'^\d+\.?\s+[А-ЯЁ]{2,}',t):current=None;continue
        if t.lower().startswith('см. также'):
            current['related'].append(t);continue
        if t.lower().startswith('дополнительная информация:'):
            additional=True;t=t.split(':',1)[1].strip()
        if re.match(r'^\d{1,2}[.*]\d',t) or code.match(t):
            seen_refs=True
            for ref in expand(t):
                bk=int(re.split(r'[.*]',ref)[0]);section='grani' if 60<=bk<=72 else ('extra' if additional else 'main')
                href,label=destination(ref)
                cur={'code':ref,'path':href,'label':label}
                if section=='grani' and additional:cur['extra']=True
                current['materials'][section].append(cur)
        elif not seen_refs and not additional and t and not t.startswith('{'):
            current['title']+=' '+t
        else:current['unparsed'].append(t)
assert len(topics)==120,len(topics)
assert topics['1.3']['materials']['grani'][0]['path']=='/books/grani-1960/91/'
assert any(x['code']=='5.245' for x in topics['1.3']['materials']['main'])
assert any(x['code']=='17.060:4/6' and x['path']=='/books/pisma-ei-rerikh-6/104/' for x in topics['1.3']['materials']['main'])
index=[];counts=defaultdict(int)
for key,topic in topics.items():
    summary={k:topic[k] for k in ('id','title','group','page','anchor')}
    summary['counts']={k:len(v) for k,v in topic['materials'].items()}
    summary['available']={k:sum(bool(x['path']) for x in v) for k,v in topic['materials'].items()}
    assert summary['group'] in groups
    for k,v in summary['counts'].items():counts[k]+=v
    index.append(summary)
    (out/f'{key}.json').write_text(json.dumps(topic,ensure_ascii=False,separators=(',',':')))
(out/'index.json').write_text(json.dumps({'groups':groups,'topics':index},ensure_ascii=False,separators=(',',':')))
print('Topics:',len(index),'references:',dict(counts),'first sample:',topics['1.3']['title'])
print('Unparsed:',[(k,v['unparsed']) for k,v in topics.items() if v['unparsed']][:15])
