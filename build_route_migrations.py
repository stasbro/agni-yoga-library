"""Map published teaching links to the corresponding updated book paragraphs."""
from pathlib import Path
import json,re,difflib
ROOT=Path(__file__).resolve().parent/'dist'
PAIRS={0:67,1:68,2:69,66:69,4:70,5:71,6:72,7:73,8:74,9:75,10:76,11:77,12:78,13:79,14:80,37:81,38:82}
def words(text):return re.findall(r'[а-яёa-z]+',text.lower().replace('ё','е'))[:75]
def load(id):return json.loads((ROOT/'data'/f'{id}.json').read_text())
def main():
 result={};report={}
 for oldid,newid in PAIRS.items():
  old,new=load(oldid),load(newid);by_number={str(r['number']):(i,r) for i,r in enumerate(new) if r.get('number')};new_words=[set(words(r['text'])) for r in new];matched=0;missing=[]
  result[f'#book/{oldid}']={'hash':f'#book/{newid}'}
  for j,row in enumerate(old):
   match=None
   if row.get('number') and oldid!=1:
    number=int(row['number'])+(400 if oldid==6 else 0);match=by_number.get(str(number))
   else:
    indices=[i for i,r in enumerate(new) if bool(r.get('intro'))==bool(not row.get('number'))]
    tokens=words(row.get('text',''));token_set=set(tokens);candidates=sorted(indices,key=lambda i:len(token_set&new_words[i])/max(1,min(len(token_set),len(new_words[i]))),reverse=True)[:5];best=None;score=0
    for i in candidates:
     ratio=difflib.SequenceMatcher(None,' '.join(tokens)[:700],' '.join(words(new[i]['text']))[:700],autojunk=False).ratio()
     if ratio>score:best=i;score=ratio
    if best is not None and score>=.45:match=(best,new[best])
   if match:
    i,target=match;entry={'hash':f'#read/{newid}/{i}','url':target['url'],'title':target['title']}
    for field in ['number','coordinate','date','section','intro','displayTitle']: 
     if field in target:entry[field]=target[field]
    result[f'#read/{oldid}/{j}']=entry;matched+=1
   else:missing.append(j)
  report[str(oldid)]={'target':newid,'matched':matched,'total':len(old),'unmatched':missing}
 (ROOT/'route-migrations.json').write_text(json.dumps(result,ensure_ascii=False));Path(__file__).with_name('route-migration-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print([(k,v['matched'],v['total']) for k,v in report.items()])
if __name__=='__main__':main()
