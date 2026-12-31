"""Recover 237 exact original headings missed by the former uppercase parser.
No database writes. All old entry IDs remain unchanged; new IDs are appended.
Regenerate context matches from the exact cited passages, not inferred content.
"""
import json,re,sqlite3,html
from collections import defaultdict,Counter
from spravochnik_recovered import ROOT,BASE,MAP,recover_html,load_recovered
from import_spravochnik import read,title_of,entry_forms,TOKEN,STOP,VOLUMES,short_title
from migrate_corpus import stem
DB=next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite'))
with sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True) as c:
    pages={int(p):body for p,body in c.execute("""SELECT l.meta_value,p.post_content FROM wp_posts p JOIN wp_posts b ON b.ID=p.post_parent JOIN wp_postmeta l ON l.post_id=p.ID AND l.meta_key='_ayl_label' WHERE b.post_name='spravochnik-agni-yogi' AND p.post_type='ayl_page' AND p.post_status='publish'""") if 3<=int(p)<=314}
    bookpages=c.execute("""SELECT b.post_name,p.post_name,p.post_content FROM wp_posts p JOIN wp_posts b ON b.ID=p.post_parent WHERE p.post_type='ayl_page' AND p.post_status='publish' AND b.post_name IN ("""+','.join('?' for _ in VOLUMES)+")",VOLUMES).fetchall()
existing={int(k):v for f in (BASE/'definitions').glob('*.json') for k,v in json.loads(f.read_text()).items()}
old_ids={int(m) for body in pages.values() for m in re.findall(r'id="sprav-entry-(\d+)"',body)}
assert len(old_ids)==13665 and old_ids<=existing.keys()
record=defaultdict(dict)
bytext=defaultdict(list)
for page,body in pages.items():
    for m in re.finditer(r'<p id="([^"]+)">(.*?)</p>',body,re.S):
        bytext[html.unescape(m[2])].append((page,m[1]))
pattern=re.compile(r'^\s*([^–—]{1,500}?)\s[–—](?:\s|$)')
new_id=max(old_ids)
for f in ('J-slov-m','J-slov-n'):
    for line in read(f):
        m=pattern.match(line)
        if not m or title_of(line):continue
        label=m[1].strip()
        head=label.split(';')[0].strip()
        if not re.sub(r'\([^)]*\)','',head).strip().isupper() or not re.search(r'[А-ЯЁA-Z]{2}',head):continue
        matches=bytext[line.strip()]
        assert len(matches)==1,(f,label,matches)
        page,anchor=matches[0]
        new_id+=1
        record[str(page)][anchor]={'id':new_id,'line':line.strip(),'label':label,'title':short_title(head.lstrip('.').strip())}
assert new_id-max(old_ids)==237
old_recovered=load_recovered()
if old_recovered:assert dict(record)==old_recovered
# Recompile full article boundaries from the original markup.
def plain(s):return html.unescape(re.sub(r'<[^>]+>','',s))
def compact(s):return re.sub(r'\s+',' ',plain(s)).strip()
defs=defaultdict(dict); aliases=defaultdict(set); references={}
new_meta={r['id']:r for rows in record.values() for r in rows.values()}
changed_pages=[]
for page,raw in sorted(pages.items()):
    new=recover_html(raw,page,record)
    assert compact(re.sub(r'</(?:p|h[1-6])>',r'\g<0> ',raw))==compact(re.sub(r'</(?:p|h[1-6])>',r'\g<0> ',new)),page
    for m in re.finditer(r'<h3 id="sprav-entry-(\d+)">.*?</h3>(.*?)(?=<h[23]\b|\Z)',new,re.S):
        i=int(m[1]);meta=existing.get(i) if i in old_ids else new_meta[i]
        assert meta
        pars=[plain(t) for t in re.findall(r'<p\b[^>]*>(.*?)</p>',m[2],re.S)]
        body='\n\n'.join(pars)
        references[i]=set()
        for cite in re.finditer(r'(?<![\d.])([1-9]|1[0-7])[.*](\d{1,4})(?:\.(\d{1,2})\.(\d{1,4}))?(?![\d.])',meta['label']+' '+body):
            book=int(cite[1]);tail=tuple(int(x) for x in cite.groups()[1:] if x is not None)
            if (book==2 and len(tail)==3) or (book!=2 and len(tail)==1):references[i].add((book,*tail))
        truncated=body[:body.rfind(' ',0,3500)]+'…' if len(body)>3500 and body.rfind(' ',0,3500)>0 else body
        # Preserve definitions from untouched pages byte for byte; affected pages
        # are rebuilt from their recovered boundaries only.
        entry={'id':i,'label':meta['label'],'title':meta['title'],'text':truncated,'page':page}
        if str(page) not in record and i in existing:entry=existing[i]
        defs[page][str(i)]=entry
        for form in entry_forms(entry['label']):
            tokens=tuple(t.lower().replace('ё','е') for t in TOKEN.findall(form))
            if tokens:aliases[tokens].add((page,i))
        if i in old_ids:assert entry['page']==existing[i]['page']
    if str(page) in record:changed_pages.append(page)
assert sum(map(len,defs.values()))==13902
assert old_ids<=set(references) and set(new_meta)<=set(references)
print('Recovered',len(new_meta),'headings on',len(changed_pages),'pages; original IDs and text preserved',flush=True)
# Rebuild contextual matching by exactly the same source-based rules as the
# original importer, but with the corrected article boundaries.
rooted=defaultdict(set)
for k,values in aliases.items():
    rk=tuple(stem(x) for x in k)
    if all(len(x)>=3 for x in rk):rooted[rk].update(values)
lengths=sorted(set(map(len,aliases))|set(map(len,rooted)),reverse=True)
booknums=dict(zip(('zov','ozarenie','obshchina','agni-yoga','bespredelnost-1','bespredelnost-2','ierarkhiya','serdtse','mir-ognennyi-1','mir-ognennyi-2','mir-ognennyi-3','aum','bratstvo'),range(1,14)))
booknums.update({v:14 for v in VOLUMES if v.startswith('nadzemnoe')})
romans={r:i for i,r in enumerate('i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx'.split(),1)}
def passage(vol,slug):
    bk=booknums[vol];suffix=slug[len(vol)+1:]
    if bk==2:
        parts=suffix.split('-')
        if len(parts)!=3 or parts[0] not in romans or parts[1] not in romans or not parts[2].isdigit():return set()
        return {(2,romans[parts[0]],romans[parts[1]],int(parts[2]))}
    if suffix.startswith('intro-'):return {(bk,0)}
    return {(bk,int(suffix))} if suffix.isdigit() else set()
byvolume=defaultdict(dict);stat=Counter()
for k,(vol,slug,body) in enumerate(bookpages):
    keys_for_page=passage(vol,slug)
    if not keys_for_page:continue
    body=re.sub(r'<(a|sup|code|pre|script|style)\b[^>]*>.*?</\1\s*>',' ',body,flags=re.I|re.S)
    spans=defaultdict(set)
    for t in re.split(r'<[^>]+>',body):
        t=html.unescape(t);toks=list(TOKEN.finditer(t));keys=[m.group().lower().replace('ё','е') for m in toks];sk=[stem(x) for x in keys]
        for pos in range(len(keys)):
            for n in lengths:
                if pos+n>len(keys):continue
                phrase=t[toks[pos].start():toks[pos+n-1].end()]
                if not re.fullmatch(r'[а-яёa-z]+(?:[\s-]+[а-яёa-z]+)*',phrase,re.I):continue
                key=tuple(keys[pos:pos+n])
                if n==1 and (key[0] in STOP or len(key[0])<3):continue
                hits={v for v in aliases.get(key,set()) if references[v[1]]&keys_for_page}
                if not hits:hits={v for v in rooted.get(tuple(sk[pos:pos+n]),set()) if references[v[1]]&keys_for_page}
                if len(hits)==1:spans[next(iter(hits))].add(phrase);break
    if spans:byvolume[vol][slug]=[[p,i,sorted(forms)] for (p,i),forms in spans.items()]
    if k%1000==0:print('Reader pages scanned',k,'/',len(bookpages),flush=True)
for vol in VOLUMES:
    previous=json.loads((BASE/f'{vol}.json').read_text())
    oldset={(slug,i,form) for slug,rows in previous.items() for p,i,forms in rows for form in forms}
    newset={(slug,i,form) for slug,rows in byvolume[vol].items() for p,i,forms in rows for form in forms}
    stat['added']+=len(newset-oldset);stat['removed']+=len(oldset-newset)
    stat['new_headword_forms']+=sum(i in new_meta for _,i,_ in newset)
    stat['pairs']+=len(newset)
    assert all(i in references for _,i,_ in newset)
# Write only after every source-text and mapping check has passed.
MAP.write_text(json.dumps(record,ensure_ascii=False,separators=(',',':')))
for p in changed_pages:(BASE/'definitions'/f'{p}.json').write_text(json.dumps(defs[p],ensure_ascii=False,separators=(',',':')))
for vol in VOLUMES:(BASE/f'{vol}.json').write_text(json.dumps(byvolume[vol],ensure_ascii=False,separators=(',',':')))
print('Context changes',dict(stat),flush=True)
