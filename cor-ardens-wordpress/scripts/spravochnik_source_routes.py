"""Map different editions by author tables and exact quotations, not raw numbering."""
from collections import defaultdict, Counter
import html, re, json

MONTHS = dict(zip("января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),range(1,13)))
SHORT = dict(zip("янв февр март апр май июнь июль авг сент окт нояб дек".split(),range(1,13)))
def strip(s):
    return html.unescape(re.sub(r'<[^>]+>',' ',s))
def words(s):
    return re.findall(r'[а-яa-z0-9]+',s.casefold().replace('ё','е'))
def source_table(root):
    s=(root/'runtime/import/spravochnik-user-input/j-pril-2.txt').read_text()
    return ''.join(chr(ord(ch)+848) if 192<=ord(ch)<=255 else 'Ё' if ch=='¨' else 'ё' if ch=='¸' else ch for ch in s)
def key(b,n,s=''):
    return (int(b),int(n)) + ((s.casefold(),) if s else ())
def from_table_date(s):
    m=re.fullmatch(r'(\d{1,2})\.(\d{1,2})\.(\d{2})',s.strip())
    return (1900+int(m[3]),int(m[2]),int(m[1])) if m else None
def local_date(s):
    m=re.match(r'\s*(\d{1,2})\s+([а-яё]+)\s*,?\s*(19\d\d)\b',s.casefold())
    return (int(m[3]),MONTHS[m[2]],int(m[1])) if m and m[2] in MONTHS else None
def grani_date(s):
    m=re.fullmatch(r'([а-яё]+)\.?\s*(\d{1,2})',s.strip().casefold())
    if m:
        mon=SHORT.get(m[1]) or next((v for k,v in SHORT.items() if m[1].startswith(k)),None)
        if mon:return (1960,mon,int(m[2]))
    return None
def grani_1960(c, table):
    orig=defaultdict(set)
    for m in re.finditer(r'(?<=\x07)60\.(\d{3})\x07([^\x07]+)(?=\x07)',table):
        orig[int(m[1])].add(grani_date(m[2]))
    orig={n:next(iter(d)) for n,d in orig.items() if len(d)==1}
    local={}
    for n,p,slug,row in c.execute("""SELECT l.meta_value,pt.meta_value,p.post_name,m.meta_value FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' JOIN wp_postmeta pt ON pt.post_id=p.ID AND pt.meta_key='_ayl_path' JOIN wp_postmeta m ON m.post_id=p.ID AND m.meta_key='_ayl_row' WHERE b.post_name='grani-1960' AND p.post_status='publish'"""):
        if not n.isdigit() or slug!='grani-1960-'+n:continue
        d=re.search(r's:4:"date";s:\d+:"([^"]*)"',row)
        local[int(n)]=(local_date(d[1]) if d else None,'/'+p.strip('/')+'/')
    a=defaultdict(list); b=defaultdict(list)
    for n,d in orig.items():
        if d:a[d].append(n)
    for n,(d,p) in local.items():
        if d:b[d].append(n)
    anchors=sorted((v[0],b[d][0]) for d,v in a.items() if len(v)==1 and len(b[d])==1)
    mapping=dict(anchors)
    for (i,j),(k,l) in zip(anchors,anchors[1:]):
        if k-i!=l-j or l<=j:continue
        # No missing rows, unequal dates, or unknown local pages inside an interval.
        if all(i+t in orig and j+t in local and orig[i+t]==local[j+t][0] for t in range(k-i+1)):
            mapping.update((i+t,j+t) for t in range(1,k-i))
    return {(60,n):(local[j][1],f'Грани Агни Йоги, 1960, § {j} (шифр справочника 60.{n:03d})') for n,j in mapping.items()}
def letters(c, table, entries):
    dates=defaultdict(set)
    for m in re.finditer(r'(?<=\x07)(1[567])\.(\d{3})([а-я]?)\x07([^\x07]+)(?=\x07)',table,re.I):
        dates[key(m[1],m[2],m[3])].add(from_table_date(m[4]))
    dates={k:next(iter(v)) for k,v in dates.items() if len(v)==1 and next(iter(v))}
    # A quotation immediately followed by an author-supplied citation.
    phrases=defaultdict(set)
    for body in c.execute("""SELECT p.post_content FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID WHERE b.post_name='spravochnik-agni-yogi' AND p.post_type='ayl_page' AND p.post_status='publish'"""):
        for m in re.finditer(r'["«]([^"«»<>]{30,2400})["»]\s*\[([^\]\n]{1,150})\]',html.unescape(body[0])):
            refs=re.findall(r'(?<!\d)(1[567])\.([0-9]{1,4})([а-я]?)(?![\dа-я])',m[2],re.I)
            if not refs:continue
            # Ellipses and editorial insertions may join unrelated text; use only a long exact segment.
            pieces=re.split(r'\.{2,}|…|\{[^}]*\}|\[[^\]]*\]',m[1])
            for piece in pieces:
                phrase=tuple(words(piece))
                if len(phrase)>=10:
                    phrases[phrase].update(key(*r) for r in refs)
    prefixes=defaultdict(set)
    # Exact 10-word segments permit a different inflection or inserted word in a long quotation.
    # A partial match needs two non-overlapping segments of the same quote.
    shards=defaultdict(list)
    for phrase in phrases:
        prefixes[phrase[:6]].add(phrase)
        if len(phrase)>=20:
            for offset in range(0,len(phrase)-9,5):
                chunk=phrase[offset:offset+10]
                prefixes[chunk[:6]].add(chunk)
                shards[phrase].append((offset,chunk))

    bydate=defaultdict(set); metadata={}; matches=defaultdict(set)
    for vol,slug,path,title,body in c.execute("""SELECT b.post_name,p.post_name,pt.meta_value,p.post_title,p.post_content FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID JOIN wp_postmeta pt ON pt.post_id=p.ID AND pt.meta_key='_ayl_path' WHERE b.post_name LIKE 'pisma-ei-rerikh-%' AND p.post_type='ayl_page' AND p.post_status='publish'"""):
        if not re.fullmatch(r'Письмо\s+\d+[а-я]?',title):continue
        path='/'+path.strip('/')+'/'
        if not re.fullmatch(r'/books/pisma-ei-rerikh-\d+/\d+/',path):continue
        parts=re.findall(r'<p\b[^>]*>(.*?)</p>',body,re.S)
        date=next((d for piece in parts[:4] if (d:=local_date(strip(piece)))),None)
        metadata[path]=(vol.rsplit('-',1)[-1],title,date)
        if date:bydate[date].add(path)
        tokens=words(strip(re.sub(r'<span[^>]*class="[^"]*docx-note-ref[^"]*"[^>]*>.*?</span>','',body,flags=re.S)))
        for i in range(len(tokens)-5):
            for phrase in prefixes.get(tuple(tokens[i:i+6]),()):
                if tuple(tokens[i:i+len(phrase)])==phrase:matches[phrase].add(path)
    evidence=defaultdict(lambda:defaultdict(set))
    for phrase,refs in phrases.items():
        candidates=set(matches[phrase])
        offsets=defaultdict(list)
        for offset,chunk in shards[phrase]:
            for path in matches[chunk]:offsets[path].append(offset)
        candidates.update(path for path,positions in offsets.items() if max(positions)-min(positions)>=10)
        if not candidates:continue
        for k in refs:
            d=dates.get(k)
            dated={path for path in candidates if d and metadata[path][2]==d}
            chosen=dated or candidates
            if len(chosen)==1:
                path=next(iter(chosen))
                evidence[k][path].add(phrase)

    result={}; methods=Counter()
    for k in dates.keys()|evidence.keys():
        d=dates.get(k); found=evidence.get(k,{})
        dated={path for path in found if d and metadata[path][2]==d}
        if dated:found={path:found[path] for path in dated}
        # Never choose a conflicting quotation or arbitrary same-day letter.
        if len(found)>1:continue
        discrepancy=False
        if found:
            path=next(iter(found))
            if d and metadata[path][2] and metadata[path][2]!=d:
                # A date typo in the early edition can be resolved only by multiple
                # independent long verbatim passages in the same later-edition letter.
                long=[p for p in found[path] if len(p)>=20 and path in matches[p]]
                independent=any(not set(a[:10])&set(b[:10]) or len(set(a)&set(b))<min(len(set(a)),len(set(b)))*0.5 for i,a in enumerate(long) for b in long[i+1:])
                if not independent:continue
                discrepancy=True
                methods['quotation_date_discrepancy']+=1
            methods['quotation']+=1
        elif d and len(bydate[d])==1:
            path=next(iter(bydate[d]));methods['date']+=1
        else:continue
        vol,title,actual=metadata[path]
        date_text=f', {actual[2]:02d}.{actual[1]:02d}.{actual[0]}' if actual else ''
        if discrepancy:date_text+=f'; в справочнике {d[2]:02d}.{d[1]:02d}.{d[0]}, текст сверен'
        result[k]=(path,f'Письма Е. И. Рерих, т. {vol}, {title.lower()}{date_text} (переход к письму)')
    print('Letters matches',dict(methods),'unique quote phrases',len(phrases),'dated rows',len(dates))
    return result
