"""Russian quotation marks, punctuation and nonbreaking spaces for reading text."""
import re,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'dist'
PREPOSITIONS=re.compile(r'(^|[\s(«„])((?:а|и|но|да|не|ни|в|во|на|к|ко|с|со|у|о|об|обо|от|ото|до|по|из|изо|за|под|подо|над|надо|при|про|для|без|безо|через|между|или|либо|что|как|чтобы|если|то|же|ли|бы|ведь))[ \t]+(?=\S)',re.I)
def typograph(value):
 value=value.replace('Светослав','Святослав').replace('светослав','святослав').replace('СВЕТОСЛАВ','СВЯТОСЛАВ')
 out=[];stack=[]
 for i,c in enumerate(value):
  previous=value[i-1] if i else '';following=value[i+1] if i+1<len(value) else ''
  if c=='«':stack.append('outer');out.append(c)
  elif c=='»':
   if stack:stack.pop()
   out.append(c)
  elif c=='„':stack.append('inner');out.append(c)
  elif c=='“' and stack and stack[-1]=='inner':stack.pop();out.append(c)
  elif c in ['"','“','”']:
   opening=c!='”' and (not stack or (previous.isspace() and following and not following.isspace()))
   if opening:
    if previous.isdigit() and not stack:out.append('″');continue
    out.append('«' if not stack else '„');stack.append('outer' if not stack else 'inner')
   else:
    out.append('“' if stack and stack[-1]=='inner' else '»')
    if stack:stack.pop()
  else:out.append(c)
 value=''.join(out).replace('...','…');value=re.sub(r'(?<=\d)[ \t]*[-–][ \t]*(?=\d)','–',value);value=re.sub(r'(?<=\s)[-–](?=\s)','—',value)
 value=re.sub(r'[ \t\u00a0]+([,.;:!?])',r'\1',value)
 value=re.sub(r'[ \t\u00a0]{2,}',lambda m:'\u00a0' if '\u00a0' in m[0] else ' ',value)
 value=re.sub(r'[ \t]+—[ \t]+','\u00a0— ',value)
 for _ in range(3):value=PREPOSITIONS.sub(lambda m:m[1]+m[2]+'\u00a0',value)
 return value

def main():
 for path in ROOT.glob('data/*.json'):
  rows=json.loads(path.read_text())
  for r in rows:
   for key in ['text','title','displayTitle','tocTitle','groupTitle','date']:
    if isinstance(r.get(key),str):r[key]=typograph(r[key])
  path.write_text(json.dumps(rows,ensure_ascii=False))
 for name in ['catalog.json','legacy-catalog.json']:
  path=ROOT/name;rows=json.loads(path.read_text())
  for r in rows:r['title']=typograph(r['title'])
  path.write_text(json.dumps(rows,ensure_ascii=False))
if __name__=='__main__':main()
