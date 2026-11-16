# coding: utf-8
import json,re
from pathlib import Path
x=json.load(open('dist/data/urusvati.json'))
gap=re.compile(r'\[[^\]]*(?:неразбор|ст[её]рт|утрачен|пропуск)[^\]]*\]',re.I)
def ws(s):return [(m[0].lower().replace('ё','е'),m.start(),m.end()) for m in re.finditer(r'[а-яёa-z0-9]+',s,re.I)]
out=[]
for c in x['cards']:
 for g in gap.finditer(c['text']):
  before=ws(c['text'][:g.start()]);after=ws(c['text'][g.end():]);candidates=[]
  for pid in c['letters']:
   src=x['letters'][pid]['text'];w=ws(src);t=[a[0] for a in w]
   for k in [6,5,4,3]:
    left=[a[0] for a in before[-k:]];right=[a[0] for a in after[:k]]
    if len(left)<k or len(right)<k:continue
    for i in range(len(t)-k):
     if t[i:i+k]!=left:continue
     for j in range(i+k,min(len(t)-k+1,i+k+25)):
      if t[j:j+k]!=right:continue
      middle=src[w[i+k-1][2]:w[j][1]].strip(' \n.,;:—–−-')
      if middle and not gap.search(middle) and '[' not in middle and len(middle)<180:candidates.append({'source':pid,'replacement':middle,'anchorWords':k})
    if candidates:break
  unique={a['replacement'].lower().replace('ё','е') for a in candidates}
  out.append({'number':c['number'],'start':g.start(),'end':g.end(),'gap':g[0],'context':c['text'][max(0,g.start()-85):g.end()+85],'candidates':candidates,'confirmed':len(unique)==1})
Path('/tmp/ay-gap-proposals.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
for a in out:print(json.dumps(a,ensure_ascii=False))
print('TOTAL',len(out),'CONFIRMED',sum(r['confirmed'] for r in out))

# Approved readings copied from the linked full records, not reconstructed by guesswork.
def apply_readings():
 from import_urusvati import body_html
 path=Path('dist/data/urusvati.json');data=json.loads(path.read_text());proposals=json.loads(Path('/tmp/ay-gap-proposals.json').read_text());changes=[]
 manual={
 '75': [('в Гер[мании] населен. [слово неразборчиво] Анг. и Ам.', 'в гор[одах] населен[ных] европ[ейцами], Ам[ериканцами] и Ан[гличанами].'),('на страшной [слово неразборчиво]','на страшном ущербе'),('[Несколько слов неразборчиво].','С т[обою] стою у Руля.')],
 '79':[('Но [слово неразборчиво] Корея','Не огорчайся, Корея')],
 '179':[('[слово неразборчиво]','[«Ор[иссу] и Цейлон» − слова зачеркнуты]')],
 '184':[('Алл. [три слова неразборчиво]','Ал[андские] остр[ова] и Даго, и Эзель')],
 '211':[('[аббревиатура неразборчива]','В. и В.')],
 '324':[('[неразборчиво]','Гром[ыко]')]
 }
 for row in data['cards']:
  original=row['text'];updated=original
  if row['number']=='80':
   src=data['letters']['3122']['text'];updated=src[src.index('Ярые накапливают'):].split('_______')[0].strip()
  else:
   for proposal in reversed([g for g in proposals if g['number']==row['number'] and g['confirmed']]):updated=updated[:proposal['start']]+proposal['candidates'][0]['replacement']+updated[proposal['end']:]
   for old,new in manual.get(row['number'],[]):
    updated=updated.replace(old,new)
  if updated!=original:
   changes.append({'number':row['number'],'before':original,'after':updated,'sources':row['letters']})
   # Each affected selection originally has one block; retain boundaries when there are several.
   old_segments=row.get('originalSegments',row['segments'])
   if len(old_segments)==1:old_segments=[{**old_segments[0],'text':updated,'html':body_html(updated)}]
   else:
    from difflib import SequenceMatcher
    edits=[op for op in SequenceMatcher(None,original,updated,autojunk=False).get_opcodes() if op[0]!='equal']
    offset=0;newsegments=[]
    for seg in old_segments:
     start=original.index(seg['text'],offset);end=start+len(seg['text']);t=seg['text']
     for tag,a,b,c,d in reversed(edits):
      if a>=start and b<=end:t=t[:a-start]+updated[c:d]+t[b-start:]
     newsegments.append({**seg,'text':t,'html':body_html(t)});offset=end
    old_segments=newsegments
   row['text']=updated;row['html']=body_html(updated);row['originalSegments']=old_segments
 for row in data['cards']+list(data['letters'].values()):row['notes']=[n for n in row.get('notes',[]) if n['id']!='15046-notes']
 row=data['letters']['15046'];row['text']=row['text'].replace('1940 год.*','1940 год.');row['html']=body_html(row['text'])
 path.write_text(json.dumps(data,ensure_ascii=False));logpath=Path('URUSVATI_READINGS_2026-11-11.json');previous=json.loads(logpath.read_text()) if logpath.exists() else [];merged={r['number']:r for r in previous};merged.update({r['number']:r for r in changes});logpath.write_text(json.dumps(list(merged.values()),ensure_ascii=False,indent=2));print('UPDATED',len(changes),'selections')
if __name__=='__main__':apply_readings()
