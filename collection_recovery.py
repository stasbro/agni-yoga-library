"""Load a local corrections overlay; confirm routes and verbatim notebook text."""
import json
import re
from pathlib import Path
RECOVERY_FILE=Path(__file__).with_name('collection_recoveries.json')
def load_collection_recoveries(path=RECOVERY_FILE):
    return json.loads(path.read_text()) if path.is_file() else {}
def recover_collection_post(post, records, dist, routes, source_dates=None, book_cache=None):
    if post['excerpts'] or not records:
        return 0
    cache=book_cache if book_cache is not None else {}
    excerpts=[]
    for rec in records:
        path=rec.get('path',''); url=rec.get('forum',''); text=rec.get('text','')
        route=routes.get(path)
        if route is None or not text:
            return 0
        if not re.fullmatch(r'https://urusvati\.group/viewtopic\.php\?p=(\d+)#p\1',url):
            return 0
        book_id,row=route
        if book_id not in cache:
            cache[book_id]=json.loads((dist/'data'/f'{book_id}.json').read_text())
        texts=cache[book_id]
        if row<0 or row>=len(texts) or text not in texts[row].get('text',''):
            return 0
        page=str(rec.get('page',''))
        normal=re.match(r'^(?:Разворот|Страница)\s*(?:№\s*)?(\d+(?:[-–.]\d+)*[а-яa-z]?)',page)
        excerpts.append({'path':path,'forum':url,'text':text,'recovery':rec.get('recovery',''),
                         'status':'quote_linked','bookId':book_id,'row':row,
                         'notebook':str(rec.get('notebook','')),'page':normal[1] if normal else page,
                         'date':(source_dates or {}).get(route,'')})
    solved={e['forum'] for e in excerpts}
    retained=[s for s in post['sources'] if not
              (s.get('status')=='source_unavailable' and s.get('forum') in solved)]
    existing={(s.get('path'),s.get('forum')) for s in retained}
    for e in excerpts:
        key=e['path'],e['forum']
        if key not in existing:
            retained.append({k:v for k,v in e.items() if k not in {'text','recovery'}})
            existing.add(key)
    post['sources']=retained
    post['excerpts']=excerpts
    return len(excerpts)
