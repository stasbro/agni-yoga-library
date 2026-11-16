from pathlib import Path
import json,urllib.request,concurrent.futures,time
ROOT=Path(__file__).resolve().parent/'dist';CACHE=Path('/tmp/ay-urusvati-all')
assets=json.loads((CACHE/'assets.json').read_text());failures=[]
def get(a):
 p=ROOT/a['local']
 if p.exists() and p.stat().st_size>1000:return None
 for attempt in range(3):
  try:
   response=urllib.request.urlopen(a['url'],timeout=45);data=response.read();assert data[:3]==b'\xff\xd8\xff' or data[:8]==b'\x89PNG\r\n\x1a\n' or data[:6] in [b'GIF87a',b'GIF89a'] or data[:4]==b'RIFF','Not a supported image'
   p.write_bytes(data);return None
  except Exception as e:
   if attempt==2:return {**a,'error':str(e)}
   time.sleep(1+attempt)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for i,failure in enumerate(pool.map(get,assets),1):
  if failure:failures.append(failure)
  if i%40==0:print('Scans',i,'/',len(assets),flush=True)
(CACHE/'asset-failures.json').write_text(json.dumps(failures,ensure_ascii=False,indent=2));print('DONE scans',len(assets),'failures',len(failures),flush=True)
