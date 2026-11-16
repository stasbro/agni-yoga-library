import urllib.request,re,json,html,concurrent.futures,pathlib
root=pathlib.Path(__file__).parent/'dist'; (root/'data').mkdir(exist_ok=True)
s=open('/tmp/agni.html').read()
links=re.findall(r'<a class="btn btn-responsive-main main[^\"]*" href="([^"]+)">([^<]+)</a>',s)
books=[(u,html.unescape(t)) for u,t in links if re.search(r'(19[2356]\d|197[012])$',t) and not any(x in t for x in ['Криптограммы','Напутствие'])]
def get(u): return urllib.request.urlopen('https://agniyoga.io'+u,timeout=40).read().decode()
def book(item):
 i,(u,t)=item; s=get(u); a=s.split('<article>')[1].split('</article>')[0]; chapters=re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',a); rows=[{'url':p,'title':html.unescape(re.sub('<[^>]+>','',v))} for p,v in chapters if p.startswith(u+'/')]; (root/'data'/f'{i}.json').write_text(json.dumps(rows,ensure_ascii=False)); return {'id':i,'title':t,'url':u,'count':len(rows)}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex: result=list(ex.map(book,enumerate(books)))
(root/'catalog.json').write_text(json.dumps(result,ensure_ascii=False)); print(len(result),'books',sum(b['count'] for b in result),'chapters')
