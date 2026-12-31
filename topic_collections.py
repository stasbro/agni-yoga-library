"""Import the supplied collection register without changing notebook source texts."""
import base64,gzip,html,json,re,hashlib
from pathlib import Path
from collection_recovery import load_collection_recoveries, recover_collection_post
from collection_footnotes import CollectionFootnotes,collection_fallback_excerpt
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'content/collections.json'
def source_data(path=SOURCE):
    return json.loads(path.read_text(encoding='utf-8'))
def forum_url(value):
    return value if re.fullmatch(r'https://urusvati\.group/view(?:topic|forum)\.php\?[a-zA-Z0-9=&;#_-]+',value or '') else ''
def import_collections(dist,routes,source_dates=None):
    source=source_data();index=[];topics=[];counts={'topics':0,'posts':0,'postsWithText':0,'passages':0,'unresolvedTargets':0}
    route_paths={f'books/{book["slug"]}/{part}/':(int(id),i) for id,book in routes.items() for i,part in enumerate(book['parts'])}
    recoveries=load_collection_recoveries(); recovery_book_cache={}
    counts.update(recoveredPosts=0,recoveredPassages=0)
    target_dir=dist/'data/collections';target_dir.mkdir(parents=True,exist_ok=True)
    footnotes=CollectionFootnotes(dist/'data')
    for section in source['sections']:
        group={'id':str(section['id']),'name':section['name'],'topics':[]}
        for original in section['topics']:
            if not re.fullmatch(r'\d+',str(original['id'])):raise ValueError('Invalid topic identifier')
            topic={'id':str(original['id']),'name':original['name'],'groupId':group['id'],'groupName':group['name'],'forum':forum_url(original['forum']),'posts':[]}
            for original_post in original['posts']:
                if not re.fullmatch(r'\d+',str(original_post['id'])):raise ValueError('Invalid post identifier')
                post={'id':str(original_post['id']),'date':original_post.get('date',''),'forum':forum_url(original_post['forum']),'excerpts':[],'sources':[]};seen=set()
                matches=[]
                for ri,ref in enumerate(original_post['references']):
                    for target in ref['targets']:
                        path=target.get('path','');route=route_paths.get(path)
                        valid=route is not None
                        link={'path':path if valid else '', 'notebook':str(target.get('notebook','')),'page':str(target.get('page','')),'forum':forum_url(ref['forum']),'status':ref.get('status','')}
                        if valid:link.update(bookId=route[0],row=route[1],date=(source_dates or {}).get(route,''))
                        else:counts['unresolvedTargets']+=1
                        for passage in target.get('passages',[]):
                            key=(path,passage['text'])
                            if key in seen:continue
                            seen.add(key);matches.append((passage.get('position',0),ri,{**link,'text':passage['text']}))
                        post['sources'].append(link)
                    if not ref['targets']:post['sources'].append({'path':'','forum':forum_url(ref['forum']),'status':ref.get('status','')})
                post['excerpts']=[m[2] for m in sorted(matches,key=lambda m:(m[0],m[1]))]
                added=recover_collection_post(post,recoveries.get(topic['id'],{}).get(post['id'],()),
                                              dist,route_paths,source_dates,recovery_book_cache)
                if added:
                    counts['recoveredPosts']+=1;counts['recoveredPassages']+=added
                for excerpt in post['excerpts']:footnotes.enrich(excerpt)
                counts['passages']+=len(post['excerpts']);counts['postsWithText']+=bool(post['excerpts']);counts['posts']+=1
                topic['posts'].append(post)
            texts=sum(bool(p['excerpts']) for p in topic['posts'])
            meta={k:topic[k] for k in ['id','name','groupId','groupName','forum']};meta.update(posts=len(topic['posts']),postsWithText=texts,excerpts=sum(len(p['excerpts']) for p in topic['posts']))
            group['topics'].append(meta);topics.append(topic);counts['topics']+=1
            (target_dir/(topic['id']+'.json')).write_text(json.dumps(topic,ensure_ascii=False,separators=(',',':')))
        index.append(group)
    footnotes.close()
    manifest={'groups':index,'stats':counts,'sourceDate':source['metadata'].get('asOf',''),'sourceSHA256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
    (dist/'collection-index.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':')))
    return manifest,topics

def collection_fallback(topic):
    e=lambda value:html.escape(str(value),quote=True)
    content=f'<div class="book-heading"><h1>Тетради Урусвати</h1></div><p class="pill">{e(topic["name"])}</p><p class="collection-result-count">{len(topic["posts"])} материалов</p>'
    posts=topic['posts']
    first=next((post for post in posts if post['excerpts']), posts[0] if posts else None)
    for post in ([first] if first is not None else []):
        content+=f'<article class="collection-post" id="collection-post-{e(post["id"])}"><h2>Материал {e(post["id"])}</h2>'
        for excerpt in post['excerpts']:
            content+='<div class="text">'+collection_fallback_excerpt(excerpt)+'</div>'
            if excerpt['path']:content+=f'<a href="{e(excerpt["path"])}">Тетрадь № {e(excerpt["notebook"])} · разворот {e(excerpt["page"])}</a>'
        if not post['excerpts']:content+='<p>В этой подборке пока нет выписок из каталога.</p>'
        content+=f'<p><a href="{e(post["forum"])}" target="_blank" rel="noopener noreferrer">Сообщение на форуме ↗</a></p></article>'
    return content
