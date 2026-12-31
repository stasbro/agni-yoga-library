"""Import the exact user-supplied 2004 electronic edition and compile contextual dictionary matches."""
from pathlib import Path
from collections import defaultdict
from html import escape, unescape
import json, re, sqlite3, sys, datetime
from migrate_corpus import ROOT, Store, blocks_html, raw_text, words, stem, require_stopped
INBOX=ROOT/'runtime/import/spravochnik-user-input'
THEME=ROOT/'wp-content/themes/cor-ardens'
OUT=THEME/'parts/spravochnik-glossary'
SLUG='spravochnik-agni-yogi'
DB=next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite'))
FILES=[('Kj-pred','Предисловие'),('J-slov-m','Толковый словарь: А–М'),('J-slov-n','Толковый словарь: Н–Я'),('J-ukaz','Указатели'),('Sist','Классификатор и систематизированный перечень'),('j-pril-1','Приложение 1. Правила формирования словарных статей'),('j-pril-2','Приложение 2. Справочные таблицы'),('A-ReadMe','Об электронной редакции')]
VOLUMES=sorted(p.stem for p in (THEME/'parts/symphony-glossary').glob('*.json'))
TRANS={i:bytes([i]).decode('cp1251',errors='replace') for i in range(192,256)}|{168:'Ё',184:'ё'}
HEAD=re.compile(r'^\s{5}([^–—]+?)\s[–—](?:\s|$)')
TOKEN=re.compile(r'[а-яёa-z]+',re.I)
STOP=set('все это она оно они что как где когда или при для над под без был были быть есть уже еще лишь чем тот эти эта так там тут мне нас вам вас ему его кто нет да мы вы наш ваш себя свой моей твоей мои твои нам сам самому сами самой самом самого себя я ты он и в с к о у по на не но а за от из до об во ко со ни же то бы если чтобы только более очень'.split())
def clean(s):
    return ''.join(' ' if c=='\x07' else c for c in s if c in '\t\n\r\x07' or ord(c)>=32)
def read(name):
    s=(INBOX/(name+'.txt')).read_text()
    if name!='A-ReadMe':s=s.translate(TRANS)
    return clean(s).splitlines()
def title_of(line):
    m=HEAD.match(line)
    if not m:return None
    h=m[1].strip()
    if not h.split(';')[0].strip().isupper():return None
    return h
def short_title(s):return s[:1]+s[1:].lower() if s else s
def compact(s):return ' '.join(s.split())
def entry_forms(label):
    for raw in label.split(';'):
        raw=compact(re.sub(r'\([^)]*\)','',raw)).strip('«»" .')
        k=raw.lower().replace('ё','е')
        if len(k)<3 or len(k)>90 or k in STOP or not re.fullmatch(r'[а-яёa-z]+(?:[ -][а-яёa-z]+){0,6}',k):continue
        yield raw
def prep():
    pages=[]; defs={}; aliases=defaultdict(set); entry_no=0; references={}
    for name,section in FILES:
        lines=read(name)
        blocks=[]; current=None; letter=''; buffer=[]; length=0; page_entries=[]; first_title=''; last_title=''; count=0
        isdict=name.startswith('J-slov')
        def flush():
            nonlocal buffer,length,page_entries,first_title,last_title,count
            if not buffer:return
            count+=1; page_no=len(pages)+1
            # one complete entry per block, no splitting the source's articles.
            caption=(section+' · '+short_title(first_title.split(';')[0])+' — '+short_title(last_title.split(';')[0])) if first_title else section+(f' · часть {count}' if count>1 else '')
            caption=caption[:180]
            pages.append({'title':caption,'html':'\n'.join(buffer)})
            if page_entries:
                d={}
                for entry in page_entries:
                    ident=entry['id'];entry['page']=page_no;d[str(ident)]=entry
                    for form in entry_forms(entry['label']):
                        toks=tuple(t.lower().replace('ё','е') for t in TOKEN.findall(form))
                        if toks:aliases[toks].add((page_no,ident))
                defs[page_no]=d
            buffer=[];length=0;page_entries=[];first_title=last_title=''
        def append_block(ls,headline=None):
            nonlocal entry_no, buffer,length,first_title,last_title
            if not ls:return
            if not any(x.strip() for x in ls):return
            size=sum(len(x) for x in ls)
            if buffer and length+size>24000:flush()
            length+=size
            if headline:
                entry_no+=1; ep=entry_no
                first_title=first_title or headline; last_title=headline
                # Preserve the complete original headword and inline definition exactly.
                first=ls[0].strip()
                split=re.split(r'(\s[–—])\s+',first,maxsplit=1)
                if len(split)==3:
                    buffer.append('<h3 id="sprav-entry-'+str(ep)+'">'+escape(split[0]+split[1])+'</h3>')
                    buffer.append('<p>'+escape(split[2])+'</p>')
                else:
                    buffer.append('<h3 id="sprav-entry-'+str(ep)+'">'+escape(first)+'</h3>')
                for line in ls[1:]:
                    if line.strip():buffer.append('<p>'+escape(line.strip())+'</p>')
                inline=re.split(r'\s[–—](?:\s|$)',ls[0].strip(),maxsplit=1)[-1].strip()
                body='\n\n'.join(x.strip() for x in ([inline]+ls[1:]) if x.strip())
                if body:
                    # Reference book numbers are specified on the source's endpapers.
                    cited=set()
                    for match in re.finditer(r'(?<![\d.])([1-9]|1[0-7])[.*](\d{1,4})(?:\.(\d{1,2})\.(\d{1,4}))?(?![\d.])',headline+' '+body):
                        book=int(match[1]); tail=tuple(int(x) for x in match.groups()[1:] if x is not None)
                        if (book==2 and len(tail)==3) or (book!=2 and len(tail)==1):cited.add((book,*tail))
                    references[ep]=cited
                    # Source excerpt; complete article is always accessible at its exact anchor.
                    if len(body)>3500:
                        limit=body.rfind(' ',0,3500)
                        body=body[:limit if limit>0 else 3500]+'…'
                    page_entries.append({'id':ep,'label':headline,'title':short_title(headline.split(';')[0].strip()),'text':body})
            else:
                for line in ls:
                    if not line.strip():continue
                    if re.fullmatch(r'[—–]\s*[А-ЯЁA-Z]\s*[—–]',line.strip()):buffer.append('<h2>'+escape(line.strip())+'</h2>')
                    else:buffer.append('<p>'+escape(line.strip())+'</p>')
        for line in lines:
            h=title_of(line) if isdict else None
            if h:
                append_block(blocks,current); blocks=[line];current=h
            elif isdict and re.fullmatch(r'[—–]\s*[А-ЯЁA-Z]\s*[—–]',line.strip()):
                append_block(blocks,current);flush();blocks=[line];current=None
            else:
                blocks.append(line)
                if not isdict and sum(map(len,blocks))>18000:
                    append_block(blocks);blocks=[]
        append_block(blocks,current);flush()
    OUT.mkdir(exist_ok=True); (OUT/'definitions').mkdir(exist_ok=True)
    for page,entries in defs.items():
        (OUT/'definitions'/f'{page}.json').write_text(json.dumps(entries,ensure_ascii=False,separators=(',',':')))
    # The reference edition explicitly lists source paragraph numbers. Match only terms whose entry cites this passage.
    exact=aliases
    rooted=defaultdict(set)
    for k,values in exact.items():
        rk=tuple(stem(x) for x in k)
        if all(len(x)>=3 for x in rk):rooted[rk].update(values)
    lengths=sorted(set(map(len,exact))|set(map(len,rooted)),reverse=True)
    booknums=dict(zip(('zov','ozarenie','obshchina','agni-yoga','bespredelnost-1','bespredelnost-2','ierarkhiya','serdtse','mir-ognennyi-1','mir-ognennyi-2','mir-ognennyi-3','aum','bratstvo'),range(1,14)))
    booknums.update({v:14 for v in VOLUMES if v.startswith('nadzemnoe')})
    romans={'i':1,'ii':2,'iii':3,'iv':4,'v':5,'vi':6,'vii':7,'viii':8,'ix':9,'x':10,'xi':11,'xii':12,'xiii':13,'xiv':14,'xv':15,'xvi':16,'xvii':17,'xviii':18,'xix':19,'xx':20}
    def passage_keys(vol,slug):
        bk=booknums[vol]; suffix=slug[len(vol)+1:]
        if bk==2:
            if suffix.startswith('intro-'):return set()
            parts=suffix.split('-')
            if len(parts)!=3 or parts[0] not in romans or parts[1] not in romans or not parts[2].isdigit():return set()
            return {(2,romans[parts[0]],romans[parts[1]],int(parts[2]))}
        if suffix.startswith('intro-'):return {(bk,0)}
        if not suffix.isdigit():return set()
        return {(bk,int(suffix))}
    c=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)
    byvolume=defaultdict(dict); matched=0; annotated=0
    for vol,slug,html in c.execute("SELECT b.post_name,p.post_name,p.post_content FROM wp_posts p JOIN wp_posts b ON p.post_parent=b.ID WHERE p.post_type='ayl_page' AND p.post_status='publish' AND b.post_name IN ("+','.join('?' for _ in VOLUMES)+")",VOLUMES):
        keys_for_page=passage_keys(vol,slug)
        if not keys_for_page:continue
        html=re.sub(r'<(a|sup|code|pre|script|style)\b[^>]*>.*?</\1\s*>',' ',html,flags=re.I|re.S)
        spans=defaultdict(set)
        for txt in re.split(r'<[^>]+>',html):
            txt=unescape(txt)
            toks=list(TOKEN.finditer(txt)); keys=[m.group().lower().replace('ё','е') for m in toks]; sk=[stem(k) for k in keys]
            for pos in range(len(keys)):
                for n in lengths:
                    if pos+n>len(keys):continue
                    # Do not match across punctuation or sentence boundaries.
                    phrase=txt[toks[pos].start():toks[pos+n-1].end()]
                    if not re.fullmatch(r'[а-яёa-z]+(?:[\s-]+[а-яёa-z]+)*',phrase,re.I):continue
                    k=tuple(keys[pos:pos+n])
                    if n==1 and (k[0] in STOP or len(k[0])<3):continue
                    hits={v for v in exact.get(k,set()) if references.get(v[1],set()) & keys_for_page}
                    if not hits:hits={v for v in rooted.get(tuple(sk[pos:pos+n]),set()) if references.get(v[1],set()) & keys_for_page}
                    if len(hits)==1:
                        spans[next(iter(hits))].add(phrase);break
        if spans:
            byvolume[vol][slug]=[[page,ident,sorted(forms)] for (page,ident),forms in spans.items()]
            matched+=len(spans);annotated+=1
    for vol in VOLUMES:(OUT/f'{vol}.json').write_text(json.dumps(byvolume[vol],ensure_ascii=False,separators=(',',':')))
    (INBOX/'prepared-pages.json').write_text(json.dumps(pages,ensure_ascii=False))
    print('Prepared',len(pages),'pages;',entry_no,'recognized headings;',len(exact),'unambiguous forms;',annotated,'reader pages;',matched,'matches',flush=True)
def install():
    require_stopped()
    pages=json.loads((INBOX/'prepared-pages.json').read_text())
    with sqlite3.connect(DB,timeout=15) as db:
        assert dict(db.execute("select option_name,option_value from wp_options where option_name in ('siteurl','home')"))=={'siteurl':'http://127.0.0.1:8877','home':'http://127.0.0.1:8877'}
        assert not db.execute("select 1 from wp_posts where post_type='ayl_book' and post_name=?",(SLUG,)).fetchone()
        backup=INBOX/('before-import-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite')
        with sqlite3.connect(backup) as saved:db.backup(saved)
        backup.chmod(0o600)
        db.execute('BEGIN IMMEDIATE')
        s=Store(db); book,fresh=s.post('ayl_book',SLUG,'Агни Йога. Справочник',slug=SLUG)
        assert fresh
        for key,v in {'_ayl_batch':'spravochnik-20261225','_ayl_local_edition':'1','_ayl_section':'shelf','_ayl_catalog':{'id':SLUG,'title':'Агни Йога. Справочник','firstPart':'1'},'_ayl_archive':{'author':'А. И. Рыженко, Н. Г. Толмачев','firstPart':'1','records':len(pages),'date':'2002 (электронная редакция 2004)'}}.items():s.meta(book,key,v)
        s.route('/books/'+SLUG+'/',book)
        for n,ch in enumerate(pages,1):
            path=f'/books/{SLUG}/{n}/'
            markup=blocks_html(ch['html'],f'{SLUG}-{n}')
            pid,new=s.post('ayl_page',f'{SLUG}:{n}',ch['title'],markup,f'{SLUG}-{n}',book,n);assert new
            for k,v in {'_ayl_path':path,'_ayl_label':str(n),'_ayl_batch':'spravochnik-20261225','_ayl_local_edition':'1'}.items():s.meta(pid,k,v)
            s.route(path,pid)
            plaintext=' '.join(raw_text(re.sub(r'</(?:p|h[1-6])>',r'\g<0> ',ch['html'])).split())
            db.execute('INSERT INTO wp_ayl_documents VALUES(?,?,?,?,?)',(pid,book,'shelf',ch['title'],plaintext))
            index={}
            for term in set(words(ch['title']+' '+plaintext)):
                term=term.replace('ё','е')
                if term and len(term)<=64:
                    index[term]=30;root=stem(term)
                    if root:index[root]=max(15,index.get(root,0))
            db.executemany('INSERT INTO wp_ayl_terms VALUES(?,?,?)',[(k,pid,v) for k,v in index.items()])
        db.execute("DELETE FROM wp_options WHERE option_name IN ('_transient_cor_first_pages_v1','_transient_timeout_cor_first_pages_v1')")
        print('Imported book',book,len(pages),'pages',flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['install']:install()
    else:prep()
