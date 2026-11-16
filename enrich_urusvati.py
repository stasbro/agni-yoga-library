"""Keep source-page boundaries and editorial notes as reusable reader metadata."""
import re,json
from pathlib import Path
from difflib import SequenceMatcher
from import_urusvati import body_html

def words(t):return [(m.group().lower().replace('ё','е'),m.start(),m.end()) for m in re.finditer(r'[\w]+',t)]
def split_collection(card,letters):
 tokens=words(card['text']);hay=[w[0] for w in tokens];cuts=[0]
 for pid in card['letters'][1:]:
  prefix=[w[0] for w in words(letters[pid]['text'])[:30]];blocks=SequenceMatcher(None,prefix,hay,autojunk=False).get_matching_blocks()
  candidates=[b for b in blocks if b.a<8 and b.size>=5 and tokens[b.b][1]>cuts[-1]]
  assert candidates,('Cannot locate source page boundary',card['id'],pid)
  block=min(candidates,key=lambda b:(b.a,-b.size));start=max(0,block.b-block.a);cuts.append(tokens[start][1])
 cuts.append(len(card['text']));assert cuts==sorted(cuts)
 return [{'letterId':pid,'text':card['text'][cuts[i]:cuts[i+1]].strip(),'html':body_html(card['text'][cuts[i]:cuts[i+1]].strip())} for i,pid in enumerate(card['letters'])]

def enrich(data):
 all_notes=[]
 for pid,row in data['letters'].items():
  marker=re.search(r'\n\s*Примечани[ея]\s+(?:редактора|автора)\s*\n',row['text'],re.I)
  if not marker:continue
  body=row['text'][marker.end():];row['notes']=[]
  for m in re.finditer(r'^\s*\*+\s*([^\n—–]+)\s*[—–]\s*(.+)',body,re.M):
   label=m[1].strip();note_body=m[2].strip();url=re.search(r'https?://[^\s]+',note_body)
   if url:note_body=note_body[:url.start()].rstrip();note_body=re.sub(r'\s*См\.\s*$','',note_body)
   note={'id':f'{pid}-{len(row["notes"])+1}','label':label,'text':note_body,'source':row['source']}
   if label=='Формоза':note['pattern']='(?:Формоз|Фирмоз)[а-яё]*'
   if url:note['href']=url[0]
   row['notes'].append(note);all_notes.append(note)
  assert row['notes'],('Unparsed editorial note',pid)
  row['text']=row['text'][:marker.start()].rstrip();row['text']=re.sub(r'(?<=[а-яёА-ЯЁ])\*+','',row['text']);row['text']=re.sub(r'\n\s*[-_─〰]{4,}\s*$','',row['text']).rstrip();row['html']=body_html(row['text'])
 for row in data['cards']:
  row['segments']=split_collection(row,data['letters'])
  notes=[n for pid in row['letters'] for n in data['letters'][pid].get('notes',[])]
  row['notes']=notes
 # Share a note with other loaded pages containing its term, once per rendered page.
 for row in data['letters'].values():
  own={n['id'] for n in row.get('notes',[])}
  for note in all_notes:
   if note['id'] not in own and re.search(note.get('pattern',re.escape(note['label'])),row['text'],re.I):row.setdefault('notes',[]).append(note)
 return data
if __name__=='__main__':
 path=Path(__file__).resolve().parent/'dist/data/urusvati.json';data=enrich(json.loads(path.read_text()));path.write_text(json.dumps(data,ensure_ascii=False));print([(r['number'],[(s['letterId'],len(s['text'])) for s in r['segments']]) for r in data['cards'] if len(r['segments'])>1])
