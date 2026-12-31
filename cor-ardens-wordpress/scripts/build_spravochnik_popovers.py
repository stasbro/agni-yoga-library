"""Compile short, source-faithful reader notes from the complete local handbook.
Resolve only explicit author cross-references; never infer definitions.
Original handbook articles and contextual term matches are unchanged.
"""
from pathlib import Path
import json, re, html, sqlite3, csv
from collections import defaultdict, Counter
from spravochnik_recovered import recover_html,load_recovered
recovered=load_recovered()

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'wp-content/themes/cor-ardens/parts/spravochnik-glossary'
entries = {v['id']: v for f in (BASE/'definitions').glob('*.json') for v in json.loads(f.read_text()).values()}
used = {i for f in BASE.glob('*.json') for rows in json.loads(f.read_text()).values() for _,i,_ in rows}
# The old popup excerpts were capped at 3500 characters, possibly mid-sentence.
# Read the complete original paragraphs from the published local articles instead.
db = next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite'))
with sqlite3.connect(db.resolve().as_uri()+'?mode=ro', uri=True) as conn:
    for page,body in conn.execute("""SELECT l.meta_value,p.post_content FROM wp_posts p JOIN wp_posts b ON b.ID=p.post_parent JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' WHERE b.post_name='spravochnik-agni-yogi' AND p.post_type='ayl_page' AND p.post_status='publish'"""):
        body=recover_html(body,int(page),recovered)
        for m in re.finditer(r'<h3 id="sprav-entry-(\d+)">.*?</h3>(.*?)(?=<h[23]\b|\Z)', body, re.S):
            i=int(m[1])
            if i in entries:
                pars=[html.unescape(re.sub(r'<[^>]+>', '', p)) for p in re.findall(r'<p\b[^>]*>(.*?)</p>',m[2],re.S)]
                if pars: entries[i]['text']='\n\n'.join(pars)

def norm(s):
    return re.sub(r'\s+', ' ', s.replace('ё','е').replace('Ё','Е').strip(' \u00a0.,"«»')).casefold()
primary=defaultdict(set); aliases=defaultdict(set); qualified=defaultdict(set)
for i,e in entries.items():
    primary[norm(e['title'])].add(i)
    if '(' in e['title']:qualified[norm(re.sub(r'\s*\([^)]*\)\s*',' ',e['title']) )].add(i)
    for alias in e['label'].split(';'):
        aliases[norm(alias)].add(i)
# Singular reference "Стихия" is repeatedly used by the compilers for the
# article "Стихии"; its actual definition explicitly begins "Стихия есть…".
primary['стихия'].add(10808)
ordinal={'первом':1,'втором':2,'третьем':3,'четвертом':4,'пятом':5,'шестом':6,'седьмом':7,'восьмом':8,'девятом':9,'десятом':10,'одиннадцатом':11,'двенадцатом':12,'тринадцатом':13,'четырнадцатом':14,'пятнадцатом':15,'шестнадцатом':16,'семнадцатом':17,'восемнадцатом':18,'девятнадцатом':19,'двадцатом':20}
sense_re=re.compile(r'\s*\(в\s+(\d+)(?:-?м|-?ом|-?ем)?\s+значении\)\s*$|\s*\(во?\s+([а-яё]+)\s+значении\)\s*$',re.I)
bib=re.compile(r'\s*\[(?:\s*\d[^\[\]]{0,240}|(?:см\.|кн\.|например,|сопоставление)\s+\d[^\[\]]{0,240})\]',re.I)
code_line=re.compile(r'^\s*\d{1,2}[.*]\d{1,4}(?:[.*]\d+)*')
see_also=re.compile(r'^\s*см\.\s*также\b',re.I)
see=re.compile(r'\bтолковани[ея]\s+см\.\s*',re.I)
same=re.compile(r'^\s*(?:то\s+же,?\s+что|см\.|иное написание термина)\s+',re.I)
sense_start=re.compile(r'^\s*(\d{1,2})\.\s+(?=\D)')
inline_xref=re.compile(r'\s*\{см\.(?:\s+[^{}]*)?\}',re.I)
def clean(s):
    s=bib.sub('',s)
    s=re.sub(r'^\s*\.\s+(?=["«„])', '', s)
    s=inline_xref.sub('',s)
    s=re.sub(r'\s*\(см\.?\)', '', s, flags=re.I)
    s=re.sub(r'\s+([,.;?!])',r'\1',s)
    return s.strip()
def resolve(raw):
    name=raw.strip(' .;')
    m=sense_re.search(name); sense=None
    if m:
        sense=int(m[1]) if m[1] else ordinal.get(norm(m[2]))
        if not sense:return None,None
        name=name[:m.start()]
    k=norm(name); candidates=primary.get(k) or aliases.get(k) or qualified.get(k)
    if not candidates or len(candidates)!=1:return None,sense
    return next(iter(candidates)),sense
def sections(e):
    result=defaultdict(list); current=None
    for p in e['text'].split('\n\n'):
        p=p.strip()
        if not p or code_line.match(p) or see_also.match(p):continue
        m=sense_start.match(p)
        if m:current=int(m[1]);p=p[m.end():]
        result[current].append(p)
    return result
def references(p):
    # Only initial, explicit editorial referrals, never cross-references inside quotations.
    if p.lstrip().startswith(('"','«','„')):return None
    m=see.search(p)
    if m and len(p[:m.start()])<350:
        return clean(p[m.end():]).rstrip('.').split(';')
    m=same.match(p)
    if m:
        return clean(p[m.end():]).rstrip('.').split(';')
    return None
def excerpt(pars, original, limit=850):
    # Split at recorded source citation boundaries; retain a whole passage where possible.
    chunks=[]
    for p in pars:
        start=0
        for m in bib.finditer(p):
            if p[:m.start()].rstrip().endswith(('"','»','”')):
                chunks.append((p[start:m.end()],m[0]));start=m.end()
        if p[start:].strip():chunks.append((p[start:], ''))
    chunks=[(clean(t),ref) for t,ref in chunks if clean(t)]
    if not chunks:return ''
    words=[w for w in re.findall(r'[а-яё]{4,}',norm(original['title']))]
    stems=[w[:max(4,len(w)-2)] for w in words]
    codes=set(re.findall(r'\d{1,2}[.*]\d{1,4}(?:\.\d+)*',original['text']))
    def score(item):
        t,ref=item; low=norm(t)
        return (3*sum(s in low for s in stems)+int(bool(codes.intersection(re.findall(r'\d{1,2}[.*]\d{1,4}(?:\.\d+)*',ref))))*2
                + (8 if re.search(r'\b(?:'+ '|'.join(map(re.escape,stems))+r')[а-яё]*\s+(?:есть|—|–|это|называется|означает)\b',low) and stems else 0))
    # Respect editorial order for direct entries; for referred entries prefer
    # passages that actually mention the original term or cite the same source.
    best=max(range(len(chunks)),key=lambda j:(score(chunks[j]),-j)) if original else 0
    text=chunks[best][0]
    if len(text)>limit:
        cut=max(text.rfind(c,100,limit) for c in ('. ','! ','? ','… '))
        opening=text[:1]
        text=(text[:cut+1] if cut>=100 else text[:text.rfind(' ',0,limit)]).rstrip(' .…')+'…'
        if opening in ('"','«','„'):text=text+ {'"':'"','«':'»','„':'“'}[opening]
    return text

all_sections={i:sections(e) for i,e in entries.items()}
def walk(i,sense,original,trail=()):
    if (i,sense) in trail or len(trail)>=9:return [],[(entries[i]['title'],'циклическая или слишком длинная отсылка')]
    possible=all_sections[i]
    if sense is not None and sense not in possible:return [],[(entries[i]['title']+f' ({sense})','значение не найдено')]
    groups=[(sense,possible[sense])] if sense is not None else list(possible.items())
    notes=[]; problems=[]
    for sn,pars in groups:
        direct=[]; refs=[]
        for p in pars:
            # Some author referrals are followed immediately by an actual quote.
            # Keep that quote as an original definition rather than treating it as a headword.
            head, sep, tail = p.partition('. "')
            r=references(head if sep else p)
            if r is None:direct.append(p)
            else:
                refs.extend(r)
                if sep:direct.append('"'+tail)
        text=excerpt(direct,original,440)
        if text:
            notes.append({'id':i,'sense':sn,'text':text})
        for ref in refs:
            target,sub=resolve(ref)
            targets=[(target,sub)] if target else []
            # Authors also separate short headword lists with commas. Split only
            # if every resulting name independently resolves exactly.
            if not targets and ',' in ref:
                parts=[resolve(x.strip()) for x in ref.split(',')]
                if all(t for t,_ in parts):targets=parts
            if not targets:
                problems.append((ref.strip(),'нет однозначной статьи'));continue
            for target,sub in targets:
                more,issues=walk(target,sub,original,trail+((i,sense),))
                notes.extend(more);problems.extend(issues)
    if not notes and not problems:problems.append((entries[i]['title'],'нет текста толкования'))
    return notes,problems

out=BASE/'popover';out.mkdir(exist_ok=True)
buckets=defaultdict(dict); issues=[]; stats=Counter()
for i in sorted(used):
    item=entries[i]
    notes,problems=walk(i,None,item)
    seen=set(); unique=[]
    for n in notes:
        key=(n['id'],n['sense'],n['text'])
        if key in seen:continue
        seen.add(key)
        target=entries[n['id']]
        unique.append({'text':n['text'],'title':target['title']+(f" · значение {n['sense']}" if n['sense'] else ''),'page':target['page'],'id':n['id']})
    has_direct=any(n['id']==i for n in unique)
    has_ref=any(n['id']!=i for n in unique)
    stats['direct']+=has_direct;stats['resolved']+=has_ref;stats['no_answer']+=not unique;stats['issues']+=bool(problems)
    if problems:
        for ref,reason in dict.fromkeys(problems):issues.append((item['title'], 'Есть толкование, не все отсылки раскрыты' if unique else 'Нет однозначного толкования', ref, reason, f'http://127.0.0.1:8877/books/spravochnik-agni-yogi/{item["page"]}/?entry={i}'))
    buckets[i//1000][str(i)]={'notes':unique[:6],'more':len(unique)>6,'incomplete':bool(problems),'fallback':clean(next(iter(all_sections[i].values()), [''])[0])[:600] if not unique and all_sections[i] else ''}
for num,items in buckets.items():
    (out/f'{num}.json').write_text(json.dumps(items,ensure_ascii=False,separators=(',',':')))
report=ROOT/'runtime/import/spravochnik-popover-review.csv'
with report.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Понятие','Статус','Отсылка','Причина','Статья']);w.writerows(sorted(issues,key=lambda row:(row[1]!='Нет однозначного толкования',row[0].casefold())))
print('entries',len(used),'stats',dict(stats),'issues',len(issues))
print('example',buckets[10]['10821'])
print('examples unresolved',issues[:20])
