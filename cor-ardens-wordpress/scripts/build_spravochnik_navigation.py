"""Compile conservative author-supplied cross-references and exact source routes."""
from pathlib import Path
from collections import defaultdict
import json, re, sqlite3, html
from migrate_corpus import ROOT, stem
from spravochnik_source_routes import source_table,grani_1960,letters
from spravochnik_recovered import recover_html,load_recovered
recovered=load_recovered()
theme=ROOT/'wp-content/themes/cor-ardens'
out=theme/'parts/spravochnik-glossary'
graph=out/'navigation'
graph.mkdir(exist_ok=True)
db=next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite'))
c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
entries={v['id']:v for f in (out/'definitions').glob('*.json') for v in json.loads(f.read_text()).values()}
def norm(s):
    return re.sub(r'\s+', ' ',s.replace('ё','е').replace('Ё','Е').strip(' .«»"')).casefold()
def root(s):
    return tuple(stem(x) for x in re.findall(r'[а-яa-z]+',norm(s)))
primary=defaultdict(set); aliases=defaultdict(set); roots=defaultdict(set)
for i,e in entries.items():
    forms=[x.strip() for x in e['label'].split(';')]
    primary[norm(forms[0])].add(i)
    for form in forms:
        aliases[norm(form)].add(i)
        base=re.sub(r'\s*\([^)]*\)\s*$', '',form)
        aliases[norm(base)].add(i)
        k=root(base)
        if k and all(len(x)>=3 for x in k):roots[k].add(i)
def resolve_raw(s,allowstem=False):
    k=norm(s)
    if not k:return None
    a=primary.get(k) or aliases.get(k)
    if a and len(a)==1:return next(iter(a))
    if not a and re.search(r'\([^)]*\)$',k):
        b=re.sub(r'\s*\([^)]*\)$','',k)
        a=primary.get(b) or aliases.get(b)
        if a and len(a)==1:return next(iter(a))
    if allowstem and not a:
        a=roots.get(root(k))
        if a and len(a)==1:return next(iter(a))
    return None
# Follow only pure author redirects, not definitions that merely start with a cross-reference.
redirects={}
for i,e in entries.items():
    m=re.fullmatch(r"\s*(?:см\.\s*(.+?)|то же, что\s*(.+?)\s*\(см\.\))\s*\.?\s*",e['text'],re.I)
    if m:
        j=resolve_raw(m[1] or m[2])
        if j and j!=i:redirects[i]=j
def canonical(i):
    seen=set()
    while i in redirects and i not in seen:
        seen.add(i);i=redirects[i]
    return i
def resolve(s,allowstem=False):
    return canonical(resolve_raw(s,allowstem))
def ref(i):
    e=entries[i]
    return [e['page'],i,e['title']]
def url(i):
    e=entries[i]
    return f"/books/spravochnik-agni-yogi/{e['page']}/#sprav-entry-{i}"
booknums={s:i for i,s in enumerate(['zov','ozarenie','obshchina','agni-yoga','bespredelnost-1','bespredelnost-2','ierarkhiya','serdtse','mir-ognennyi-1','mir-ognennyi-2','mir-ognennyi-3','aum','bratstvo'],1)}
# Reference edition specifies 1926 Obshchina and three-volume Letters; local editions differ.
booknums.pop('obshchina')
booknums.update({f'nadzemnoe-{i}':14 for i in range(1,5)})
booknums.update({f'grani-{1900+i}':i for i in range(61,73)})
roman={x:i for i,x in enumerate('i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx'.split(),1)}
booklabels={1:'Зов',2:'Озарение',4:'Агни Йога',5:'Беспредельность I',6:'Беспредельность II',7:'Иерархия',8:'Сердце',9:'Мир Огненный I',10:'Мир Огненный II',11:'Мир Огненный III',12:'Аум',13:'Братство',14:'Надземное'}
booklabels.update({i:f'Грани Агни Йоги, {1900+i}' for i in range(61,73)})
routes=defaultdict(set)
for vol,slug,path,label in c.execute("""SELECT b.post_name,p.post_name,pth.meta_value,l.meta_value FROM wp_posts p JOIN wp_posts b ON b.ID=p.post_parent JOIN wp_postmeta pth ON pth.post_id=p.ID AND pth.meta_key='_ayl_path' JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' WHERE p.post_type='ayl_page' AND p.post_status='publish' AND b.post_status='publish' AND b.post_name IN ("""+','.join('?'*len(booknums))+')',tuple(booknums)):
    bk=booknums[vol]; suffix=slug[len(vol)+1:]; key=None
    if bk==2:
        sp=suffix.split('-')
        if len(sp)==3 and sp[0] in roman and sp[1] in roman and sp[2].isdigit() and str(label).isdigit() and int(sp[2])==int(label):
            key=(bk,roman[sp[0]],roman[sp[1]],int(sp[2]))
    elif suffix.isdigit() and str(label).isdigit() and int(suffix)==int(label):key=(bk,int(suffix))
    if key and re.fullmatch(r'/?books/[a-z0-9-]+/[a-z0-9-]+/?',path):routes[key].add('/'+path.strip('/')+'/')
routes={k:next(iter(v)) for k,v in routes.items() if len(v)==1}
table=source_table(ROOT)
edition_routes=grani_1960(c,table)
print('1960 verified routes',len(edition_routes),'60.092',edition_routes.get((60,92)))
edition_routes.update(letters(c,table,entries))
cite=re.compile(r'(?<![\d.])([1-9]|1[0-7]|6[0-9]|7[0-2])[.*](\d{1,4})(?:\.(\d{1,2})\.(\d{1,4}))?([а-яa-z])?(?::\d+(?:/\d+)?)?(?![\dа-яa-z]|\.\d|:\d)',re.I)
def citation(m):
    key=tuple(int(x) for x in m.groups()[:4] if x is not None)
    if m[5]:key+=(m[5].casefold(),)
    if key in edition_routes:return edition_routes[key]
    if key not in routes:return None
    return routes[key],booklabels[key[0]]+', § '+'.'.join(map(str,key[1:]))
def anchor(text,href,cls,title=''):
    return '<a class="'+cls+'" href="'+html.escape(href,quote=True)+'"'+(' title="'+html.escape(title,quote=True)+'"' if title else '')+'>'+html.escape(text,quote=False)+'</a>'
page_data={}; related=defaultdict(dict); sources=defaultdict(dict); count=defaultdict(int); sense_parts=defaultdict(list)
for page,path,body in c.execute("""SELECT l.meta_value,p.post_name,p.post_content FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' WHERE b.post_name='spravochnik-agni-yogi' AND p.post_type='ayl_page' AND p.post_status='publish'"""):
    if not str(page).isdigit():continue
    page=int(page); body=recover_html(body,page,recovered); data={}; current=None
    for tag in re.finditer(r'<h3 id="sprav-entry-(\d+)">.*?</h3>|<p id="([^"]+)">(.*?)</p>',body,re.S):
        if tag[1]:
            current=int(tag[1]);continue
        if not (315<=page<=347) and (not current or current not in entries or entries[current]['page']!=page):continue
        raw=tag[3]
        if '<' in raw:continue
        text=html.unescape(raw); matches=[]
        if current and current in entries:sense_parts[current].append((tag[2],text))
        def term(start,end,target,allowstem=False):
            i=resolve(target,allowstem)
            if current and i and i!=current and start<end:
                matches.append((start,end,url(i),'sprav-xref',entries[i]['title'],i))
                return True
            return False
        # Author's named references, including parenthetical qualifiers in braces.
        for m in re.finditer(r'\{см\.\s*([^{}]*)\}|\(см\.\s*([^()]*)\)',text,re.I):
            dest=(m[1] if m[1] is not None else m[2]).strip()
            if dest:
                term(m.start(),m.end(),dest)
            else:
                # Bare {см.}: use the preceding phrase only when unambiguous.
                left=text[:m.start()].rstrip(' ,.!?«»"')
                suffix=list(re.finditer(r'[а-яёa-z]+(?:[-‑][а-яёa-z]+)*',left,re.I))
                for n in range(min(7,len(suffix)),0,-1):
                    st=suffix[-n].start(); phrase=left[st:]
                    if not re.fullmatch(r'[а-яёa-z]+(?:[\s‑-]+[а-яёa-z]+)*',phrase,re.I):continue
                    if term(st,m.end(),phrase,True):break
        # Standalone redirects and the semicolon-delimited "См. также" list.
        m=re.match(r'^\s*(см\.\s*(?:также\s+)?)(.+)$',text,re.I)
        if m and not m[2].lower().startswith(('в указателе','в разделе')):
            tail=m[2]
            for piece in re.finditer(r'[^;]+',tail):
                part=piece.group().strip()
                part=re.split(r'\s*\[\d',part,1)[0].rstrip(' .')
                if part:
                    start=m.start(2)+piece.start()+len(piece.group())-len(piece.group().lstrip())
                    term(start,start+len(part),part)
        spans=[(m.start(),m.end()) for m in re.finditer(r'\[[^\[\]]+\]',text)]
        if re.fullmatch(r'[\d.*;,\s–—:/()\-абвАБВ]+',text):spans=[(0,len(text))]
        # Index citations follow the entry's dash; classifier lists are explicitly numeric.
        if 315<=page<=334:
            m=re.search(r'\s[–—]\s*(?=\d{1,2}[.*]\d)',text)
            if m:spans.append((m.end(),m.end()+len(re.split(r'(?i)см\.|в Толковом',text[m.end():],1)[0])))
        elif 335<=page<=347:
            m=re.match(r'^Дополнительная информация:\s*(?=\d)',text,re.I)
            if m:spans.append((m.end(),len(text)))
        for start,end in spans:
            for m in cite.finditer(text,start,end):
                got=citation(m)
                if got:
                    matches.append((m.start(),m.end(),got[0],'sprav-source-link',got[1],None))
        if not matches:continue
        pos=0; pieces=[]
        for a,b,href,cls,title,target in sorted(matches,key=lambda x:(x[0],-x[1])):
            if a<pos:continue
            pieces.append(html.escape(text[pos:a],quote=False));pieces.append(anchor(text[a:b],href,cls,title));pos=b
            if target:related[current][target]=None;count['crossrefs']+=1
            else:
                if current:sources[current][href]=title
                count['citations' if current else 'section_citations']+=1
        pieces.append(html.escape(text[pos:],quote=False))
        data[tag[2]]={'text':text,'html':''.join(pieces)}
    if data:page_data[page]=data
back=defaultdict(set)
for i,targets in related.items():
    for j in targets:back[j].add(i)
def sortedrefs(nums):return [ref(i) for i in sorted(nums,key=lambda k:(norm(entries[k]['title']),k))]
def previews(i):
    groups=defaultdict(list);number=None
    for anchor,text in sense_parts[i]:
        m=re.match(r'^\s*(\d{1,2})\.\s+(?=\D)',text)
        if m:number=int(m[1]);text=text[m.end():]
        groups[number].append((anchor,text))
    if not any(k is not None for k in groups):return {}
    if None in groups and 1 not in groups and 2 in groups:groups[1]=groups.pop(None)
    result={}
    for n,pars in groups.items():
        if n is None:continue
        for anchor,text in pars:
            text=re.sub(r'\s*\[\d[^\[\]]*\]','',text).strip()
            if not text or re.match(r'^\d+[.*]\d|^См\.\s+также',text,re.I):continue
            if len(text)>700:
                end=max(text.rfind(c,120,700) for c in ('. ','? ','! ','… '))
                cut=end+1 if end>120 else text.rfind(' ',0,700)
                text=text[:cut].rstrip(' .…')+'…'
            result[str(n)]={'text':text,'anchor':anchor};break
    return result

for page in sorted(set(e['page'] for e in entries.values())|set(range(315,348))):
    # The data is display-only. Existing WordPress paragraphs and anchors remain authoritative.
    metadata={}
    for i,e in entries.items():
        if e['page']==page:
            metadata[str(i)]={'related':[ref(j) for j in related[i]],'back':sortedrefs(back[i]),'sources':[[u,t] for u,t in sources[i].items()]}
            senses=previews(i)
            if senses:metadata[str(i)]['senses']=senses
    (graph/f'{page}.json').write_text(json.dumps({'paragraphs':page_data.get(page,{}),'entries':metadata},ensure_ascii=False,separators=(',',':')))
index=[[e['page'],i,e['title'],e['label'],canonical(i),entries[canonical(i)]['page']] for i,e in sorted(entries.items(),key=lambda x:(norm(x[1]['title']),x[0]))]
(graph/'index.json').write_text(json.dumps(index,ensure_ascii=False,separators=(',',':')))
print(dict(count),'entries',len(entries),'with links',len([i for i in entries if related[i] or sources[i]]),'routes',len(routes))
print('Fohat:',sortedrefs(related[12434]),sources[12434])
