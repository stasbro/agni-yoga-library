"""Local SQLite-only corpus migration, stopped WordPress required. Never modifies source project."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import collections,datetime,hashlib,json,re,shutil,sqlite3,sys,socket
from prepare_pilot import visible_text, canonical_image
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT.parent;DIST=SOURCE/'dist'
sys.path.insert(0,str(SOURCE))
from morphology import stem,words

def serialize(v):
    if v is None:return 'N;'
    if isinstance(v,bool):return 'b:'+str(int(v))+';'
    if isinstance(v,int):return 'i:'+str(v)+';'
    if isinstance(v,str):return 's:'+str(len(v.encode()))+':"'+v+'";'
    pairs=list(v.items()) if isinstance(v,dict) else list(enumerate(v))
    return 'a:'+str(len(pairs))+':{'+''.join(serialize(k)+serialize(x) for k,x in pairs)+'}'

def raw_text(markup):
    class Text(HTMLParser):
        def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
        def handle_starttag(self,t,a):
            if self.skip:self.skip+=t not in ('br','img','hr')
            elif 'docx-note-ref' in dict(a).get('class','').split():self.skip=1
            elif t=='br':self.parts.append(' ')
        def handle_endtag(self,t):
            if self.skip:self.skip-=1
        def handle_data(self,t):
            if not self.skip:self.parts.append(t)
    p=Text();p.feed(markup);return ''.join(p.parts)

def norm_map(t):
    result=[];positions=[]
    for i,c in enumerate(t):
        if c.isspace():
            if not result or result[-1]==' ':continue
            c=' '
        result.append(c);positions.append(i)
    if result and result[-1]==' ':result.pop();positions.pop()
    return ''.join(result),positions

def blocks_html(markup,key):
    safe=re.sub('[^a-zA-Z0-9-]','-',key);i=0
    def block(m):
        nonlocal i;i+=1
        return re.sub(r'^<p\b',f'<p id="ayl-{safe}-b{i}"',m[0],count=1)
    return re.sub(r'<p(?:\s[^>]*)?>.*?</p>',block,markup,flags=re.S)

def paragraph_blocks(html):return [(m[1],m[0]) for m in re.finditer(r'<p\b[^>]*\bid="(ayl-[a-zA-Z0-9-]+)"[^>]*>.*?</p>',html,re.S)]

def link_excerpt(text,html):
    """Exact, unique source ranges only; never fuzzy-match a different statement."""
    blocks=paragraph_blocks(html);paragraphs=[];joined='';spans=[]
    for key,h in blocks:
        raw=raw_text(h);normal,mapping=norm_map(raw)
        if joined:joined+=' '
        spans.append((len(joined),len(joined)+len(normal),key,raw,mapping));joined+=normal
    chunks=[norm_map(t)[0] for t in re.split(r'\[(?:…|\.\.\.)\]|(?<!\w)\.{3}(?!\w)',text)]
    chunks=[t for t in chunks if t]
    refs=[];cursor=0
    for chunk in chunks:
        pos=joined.find(chunk,cursor)
        if pos<0 or joined.find(chunk,pos+1)>=0:return None
        end=pos+len(chunk)
        for a,b,key,raw,mapping in spans:
            lo=max(a,pos);hi=min(b,end)
            if lo<hi:
                start=mapping[lo-a];stop=mapping[hi-a-1]+1
                refs.append({'block_id':key,'start':start,'end':stop,'digest':hashlib.sha256(raw.encode()).hexdigest()})
        cursor=end
    return refs or None

def display_html(row):
    display=row.get('display') or {}
    if isinstance(display.get('html'),str):return display['html']
    if isinstance(row.get('html'),str):return row['html']
    return ''.join('<p>'+escape(p).replace('\n','<br>')+'</p>' for p in row.get('text','').split('\n\n') if p)

class Store:
    def __init__(self,db):
        self.db=db;self.now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        self.ids={(t,str(k)):i for i,t,k in db.execute("SELECT p.ID,p.post_type,m.meta_value FROM wp_posts p JOIN wp_postmeta m ON m.post_id=p.ID AND m.meta_key='_ayl_key'")}
        self.stats=collections.Counter();self.expected=[]
    def meta(self,i,k,v):
        value=serialize(v) if isinstance(v,(list,dict,bool)) else str(v)
        self.db.execute('DELETE FROM wp_postmeta WHERE post_id=? AND meta_key=?',(i,k));self.db.execute('INSERT INTO wp_postmeta(post_id,meta_key,meta_value) VALUES(?,?,?)',(i,k,value))
    def post(self,t,key,title,html='',slug='',parent=0,order=0):
        old=self.ids.get((t,str(key)))
        if old:self.stats['existing_preserved']+=1;return old,False
        fields={'post_author':1,'post_date':self.now,'post_date_gmt':self.now,'post_content':html,'post_title':title,'post_excerpt':'','post_status':'publish','comment_status':'closed','ping_status':'closed','post_password':'','post_name':slug,'to_ping':'','pinged':'','post_modified':self.now,'post_modified_gmt':self.now,'post_content_filtered':'','post_parent':parent,'guid':'','menu_order':order,'post_type':t,'post_mime_type':'','comment_count':0}
        cur=self.db.execute('INSERT INTO wp_posts('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',list(fields.values()));i=cur.lastrowid
        self.db.execute('UPDATE wp_posts SET guid=? WHERE ID=?',('http://127.0.0.1:8877/?p='+str(i),i))
        self.meta(i,'_ayl_key',str(key));self.meta(i,'_ayl_batch','stage4');self.ids[t,str(key)]=i;self.stats[t]+=1;return i,True
    def route(self,path,i):
        if not path:return
        path=path.split('?',1)[0] if not path.startswith('#') else path
        if not path.startswith('#'):path='/'+path.strip('/')+'/'
        existing=self.db.execute('SELECT post_id FROM wp_ayl_routes WHERE path=?',(path,)).fetchone()
        if existing and existing[0]!=i:raise ValueError('Route collision '+path)
        self.db.execute('INSERT OR IGNORE INTO wp_ayl_routes(path,post_id) VALUES(?,?)',(path,i))

def require_stopped():
    with socket.socket() as sock:
        if sock.connect_ex(('127.0.0.1',8877))==0:raise RuntimeError('Stop local WordPress before changing its SQLite database')

def main():
    require_stopped()
    dbfile=next((ROOT/'runtime/site/wp-content/database').rglob('.ht.sqlite'))
    backup=ROOT/'runtime/stage4-before/database.sqlite'
    if not backup.exists():raise RuntimeError('Create stage4-before backup first')
    db=sqlite3.connect(dbfile);db.execute('PRAGMA foreign_keys=ON');db.execute('BEGIN IMMEDIATE');s=Store(db)
    db.execute('CREATE TABLE IF NOT EXISTS wp_ayl_routes(path TEXT PRIMARY KEY,post_id INTEGER NOT NULL)')
    routes=json.loads((DIST/'routes-manifest.json').read_text());catalog=json.loads((DIST/'catalog.json').read_text());page_map={};all_pages={};issues=[];manifest=[]
    assets=ROOT/'wp-content/plugins/agni-library/assets/corpus';assets.mkdir(exist_ok=True)
    image_files=set()
    def transform(h,key):
        def image(m):
            src=m[1]
            if src.startswith(('https://','http://','data:','/')):return m[0]
            file=(DIST/src).resolve()
            if not file.is_relative_to(DIST.resolve()) or not file.is_file():raise ValueError('Missing or unsafe image '+src)
            image_files.add(str(file));name=hashlib.sha256(src.encode()).hexdigest()[:16]+file.suffix
            if not (assets/name).exists():shutil.copy2(file,assets/name)
            return 'src="/wp-content/plugins/agni-library/assets/corpus/'+name+'"'
        h=re.sub(r'src="([^"]+)"',image,h);h=re.sub(r'<img\b[^>]*>',canonical_image,h)
        return blocks_html(h,key)
    for book in catalog:
        key=str(book['id']);route=routes['books'][key];section='urusvati' if book.get('kind')=='archive-notebook' else 'grani' if book['title'].startswith('Грани') else 'shelf' if book.get('group')=='additional' else 'mahatma' if book.get('group')=='mahatma' else 'agni-yoga'
        rows=json.loads((DIST/f'data/{key}.json').read_text());archive=book.get('archive',{});desc=archive.get('description','')
        bid,new=s.post('ayl_book',key,book['title'],'<p>'+escape(desc)+'</p>' if desc else '',route['slug'])
        if new:s.meta(bid,'_ayl_archive',{**archive,'records':len(rows)});s.meta(bid,'_ayl_section',section);s.meta(bid,'_ayl_catalog',book)
        elif key=='209':s.meta(bid,'_ayl_section','urusvati')
        s.route('books/'+route['slug'],bid);s.route('#book/'+key,bid)
        for index,row in enumerate(rows):
            part=route['parts'][index];pk=key+':'+part;path='books/'+route['slug']+'/'+part+'/'
            h=transform(display_html(row),pk)
            pid,new=s.post('ayl_page',pk,row.get('displayTitle',row.get('title',part)),h,route['slug']+'-'+part,bid,index)
            if new:
                for k,v in {'_ayl_path':path,'_ayl_label':str(row.get('navLabel',row.get('number',row.get('title',part)))),'_ayl_notes':row.get('display',{}).get('notes',row.get('notes',[])),'_ayl_row':{k:v for k,v in row.items() if k not in ('html','display','text','notes')},'_ayl_source_hash':hashlib.sha256(json.dumps(row,ensure_ascii=False,sort_keys=True).encode()).hexdigest()}.items():s.meta(pid,k,v)
            if row.get('omitFromReader'):s.meta(pid,'_ayl_omit_search',1)
            actual=db.execute('SELECT post_content FROM wp_posts WHERE ID=?',(pid,)).fetchone()[0]
            if actual!=h:issues.append({'type':'existing_text_differs','key':pk})
            s.route(path,pid);s.route('#read/'+key+'/'+str(index),pid);s.route(row.get('url',''),pid)
            page_map[key,index]=pid;all_pages[pid]=actual
            manifest.append({'id':pid,'key':pk,'hash':hashlib.sha256(actual.encode()).hexdigest(),'notes':len(row.get('display',{}).get('notes',row.get('notes',[])))})
        print('Prepared',key,len(rows),flush=True)
    # Legacy forum letters and international-policy materials are distinct published sources.
    u=json.loads((DIST/'data/urusvati.json').read_text());special,new=s.post('ayl_book','legacy-urusvati','Миры земные и Тонкие — архивные материалы',slug='urusvati-legacy')
    if new:s.meta(special,'_ayl_section','legacy');s.meta(special,'_ayl_archive',{'records':len(u['cards'])+len(u['letters']),'description':'Архив опубликованных материалов прежнего сайта'})
    for n,(key,row) in enumerate(list(u['letters'].items())+[('world-'+str(i),r) for i,r in enumerate(u['cards'])]):
        pk='legacy:'+key;path=('notebook/'+key if not key.startswith('world-') else 'worlds/157/'+key[6:])+'/'
        pid,new=s.post('ayl_page',pk,row.get('title','Международная политика · '+str(row.get('number',key))),transform(row.get('html','<p>'+escape(row.get('text',''))+'</p>'),pk),'legacy-'+key,special,n)
        if new:s.meta(pid,'_ayl_path',path);s.meta(pid,'_ayl_label',row.get('title',str(row.get('number',key))));s.meta(pid,'_ayl_notes',row.get('notes',[]));s.meta(pid,'_ayl_row',{'date':row.get('date','')})
        s.route(path,pid);s.route('#'+path.strip('/'),pid)
    # Every original material retained, with its original grouping and source attribution.
    for f in sorted((DIST/'data/collections').glob('*.json')):
        topic=json.loads(f.read_text());refs=[];items=[]
        cid,new=s.post('ayl_collection',str(topic['id']),topic['name'],slug=str(topic['id']))
        if not new and str(topic['id'])!='569':continue
        for post in topic['posts']:
            indices=[]
            for j,e in enumerate(post['excerpts']):
                pid=page_map.get((str(e.get('bookId')),e.get('row')));text=e.get('plainText',e['text']);segs=link_excerpt(text,all_pages.get(pid,'')) if pid else None
                if segs:
                    ref={'page_id':pid,'block_id':segs[0]['block_id'],'segments':segs,'source_path':e['path'],'legacy_post':str(post['id']),'date':e.get('date','')};s.stats['linked_excerpts']+=1
                else:
                    # Editorial source differs from the notebook; keep it once as an attributed source, never substitute guessed text.
                    digest=hashlib.sha256(json.dumps(e,ensure_ascii=False,sort_keys=True).encode()).hexdigest();pk='excerpt:'+digest
                    chunks=[];start=0;notes=[]
                    for index,note in enumerate(e.get('footnotes',[])):
                        left,right=note['start'],note['end']
                        if left<start or e['text'][left:right]!=note['number']:continue
                        number=index+1;chunks.append(escape(e['text'][start:left]));chunks.append(f'<span class="docx-note-ref docx-note-{number}">{escape(note["number"])}</span>');start=right
                        notes.append({'id':f'docx-{number}','number':str(number),'label':note['label'],'html':note['html'],'text':note['text']})
                    chunks.append(escape(e['text'][start:]));html='<p>'+''.join(chunks).replace('\n\n','</p><p>').replace('\n','<br>')+'</p>'
                    eid,enew=s.post('ayl_page',pk,'Архивный отрывок · '+str(post['id']),blocks_html(html,pk),'excerpt-'+digest[:24],0)
                    if enew:s.meta(eid,'_ayl_quote_source',{'path':e.get('path',''),'forum':e.get('forum',''),'source_page_id':pid,'footnotes':e.get('footnotes',[])});s.meta(eid,'_ayl_notes',notes)
                    block=paragraph_blocks(db.execute('SELECT post_content FROM wp_posts WHERE ID=?',(eid,)).fetchone()[0]);ref={'page_id':eid,'block_id':block[0][0] if block else '', 'whole_excerpt':True,'source_path':e.get('path',''),'source_page_id':pid or 0,'legacy_post':str(post['id']),'review':True,'date':e.get('date','')};s.stats['archived_excerpts']+=1;issues.append({'type':'excerpt_needs_review','collection':topic['id'],'post':post['id'],'passage':j,'source':e.get('path','')})
                indices.append(len(refs));refs.append(ref)
            items.append({'id':str(post['id']),'date':post.get('date',''),'forum':post.get('forum',''),'sources':post.get('sources',[]),'refs':indices})
        # Pilot collection remains unchanged, preserving existing editor order and references.
        if str(topic['id'])=='569' and not new:
            s.meta(cid,'_ayl_group',{'id':topic['groupId'],'name':topic['groupName']});continue
        s.meta(cid,'_ayl_refs',refs);s.meta(cid,'_ayl_items',items);s.meta(cid,'_ayl_group',{'id':topic['groupId'],'name':topic['groupName']});s.meta(cid,'_ayl_origin',{'forum':topic['forum'],'posts':len(items)})
        s.route('collections/'+str(topic['id']),cid)
    for a in json.loads((SOURCE/'journal_articles.json').read_text()):
        html=''.join('<!-- wp:paragraph --><p>'+escape(t)+'</p><!-- /wp:paragraph -->' for t in [a.get('author','')]+a['paragraphs']+[a.get('source',''),a.get('date','')] if t)
        aid,new=s.post('post',a['slug'],a['title'],html,a['slug']);s.route('journal/'+a['slug'],aid)
    for old,target in json.loads((DIST/'route-migrations.json').read_text()).items():
        dest=target.get('hash','');row=db.execute('SELECT post_id FROM wp_ayl_routes WHERE path=?',(dest,)).fetchone()
        if row and not db.execute('SELECT 1 FROM wp_ayl_routes WHERE path=?',(old,)).fetchone():s.route(old,row[0])
    db.execute("DELETE FROM wp_options WHERE option_name LIKE '_transient_%' OR option_name LIKE '_site_transient_%'")
    s.meta(special,'_ayl_hidden_catalog',1)
    db.commit();db.close()
    out=ROOT/'runtime/import';(out/'stage4-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False));
    if not (out/'stage4-issues.json').exists():(out/'stage4-issues.json').write_text(json.dumps(issues,ensure_ascii=False,indent=2))
    report={'catalog_books':len(catalog),'catalog_pages':len(manifest),'legacy_pages':len(u['cards'])+len(u['letters']),'collections':len(list((DIST/'data/collections').glob('*.json'))),'counts':dict(s.stats),'issues':len(issues),'images_copied':len(image_files)};
    target=out/('stage4-repeat-report.json' if (out/'stage4-report.json').exists() else 'stage4-report.json');target.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
