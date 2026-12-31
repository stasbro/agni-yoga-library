import json,re,collections
t,a=json.load(open('runtime/import/yoga/raw.json'));allcoords=json.load(open('runtime/import/yoga/lines.json'))
def page(i):
 ls=[x.strip() for x in a[i-1].splitlines() if x.strip()]
 coords=allcoords[i-1];xx=[(x,y) for j,(x,y,s) in enumerate(coords) if not j or abs(coords[j-1][1]-y)>3]
 return ls,xx
from pathlib import Path
from html import escape
# PDF page -> first line of heading and number of display lines in this edition
starts={9:(0,1),12:(0,3),19:(13,2),32:(14,2),41:(13,2),48:(34,2),56:(2,3),66:(18,2),77:(24,1),
88:(0,2),90:(10,1),94:(25,1),99:(32,2),101:(25,1),103:(31,1),108:(8,1),111:(4,1),113:(33,2),116:(12,1),118:(27,1),
124:(0,3),126:(13,1),129:(15,2),131:(13,1),133:(0,2),136:(11,2),137:(22,1),140:(33,2),142:(27,2),148:(6,1),
152:(0,1),155:(0,1),156:(0,1),171:(18,1),186:(28,1),207:(4,1),218:(14,1),227:(34,1),241:(0,2),250:(10,2),263:(0,1),274:(0,1),287:(0,1),296:(24,1),316:(12,1),329:(0,2),344:(23,2),361:(15,2),373:(0,2),
391:(0,0),392:(0,1),394:(0,1),405:(10,2),414:(3,2),427:(10,2),433:(0,2),437:(23,2),445:(0,2),454:(17,2),460:(0,3),463:(0,1),466:(0,1),469:(20,1),472:(0,1),473:(34,1),475:(34,1),480:(0,0),492:(0,1),512:(0,1)}
titles={i:x.strip().replace('м е с т е','месте').replace('м и р у','миру').replace('то ж е','то же').replace(' г )',' г.)').replace('1895 )','1895)') for i,x in t}
titles.update({391:'Раджа-йога',475:titles[476],152:'Песнь Санниясина',124:'Пара-бхакти. Подготовительное отречение',12:'Карма-йога. Глава I. Влияние Кармы на характер',88:'Бхакти-йога. Предисловие издателя',155:'Джнана-йога. Предисловие',460:'Шесть наставлений о Раджа-йоге'})
def clean(s):
 s=' '.join(s.split()).replace('всевща&щ','всеведущ').replace('упр&жнений','упражнений').replace('оч$нь','очень').replace('женщина..Я','женщина. Я')
 for k,v in [('С л о во','Слово'),('Ш есть','Шесть'),('Радж а-Йоге','Раджа-Йоге'),('« гВеданта»','«Веданта»'),('Бхсгавадгата','Бхагавадгита'),('1 9-го века','19-го века'),('18 96','1896'),('освобожден1 ному','освобожденному'),('Рерих Всегда','Рерих «Всегда'),('Вивекананды..."','Вивекананды…»')]:s=s.replace(k,v)
 return re.sub(r'\s+([,.;:!?»])',r'\1',s).replace('« ','«')
def join(s,line):
 if s.endswith('\xad'):return s[:-1]+line
 if s.endswith('-') and line[0].islower() and not re.search(r'(?:из|по|кое|кто|что|какой|когда|все|во|какая|который|где|как|йога)-$',s,re.I):return s[:-1]+line
 return s+' '+line if s else line
chapters=[];notes={};pars=[];title=''
def close():
 if not pars:return
 chapters.append(dict(title=title,paragraphs=pars.copy(),notes=notes.copy()))
 pars.clear();notes.clear()
for i in range(9,514):
 if i in [10,11,86,87,150,151,389,390,477,478,479,490,491]:continue
 ls,coords=page(i)
 assert len(ls)==len(coords)
 start,skip=starts.get(i,(-1,0))
 # Distinguish printed notes from numbered lists and printer signatures.
 bodylen=len(ls);foot={}
 if i!=207:
  for j,s in enumerate(ls):
   if re.match(r'^1\s+[^*\d]',s) and j>10:
    bodylen=j;break
 for s in ls[bodylen:]:
  m=re.match(r'^(\d)\s+(.+)',s)
  if m:foot[m[1]]=m[2]
  elif foot:foot[max(foot)]=join(foot[max(foot)],s)
 if i==96:ls=[s.replace('освобожден1','освобожден') for s in ls]
 if i==110:ls[37]=ls[37].replace('Вселенной»','Вселенной»2')
 if i==512:ls[6]=ls[6].replace('отрицания','отрицания1')
 left=sorted(x for x,y in coords)[len(coords)//5]
 for j,line in enumerate(ls[:bodylen]):
  if j==start:
   close();title=titles[i]
  if start>=0 and start<=j<start+skip:continue
  if re.fullmatch(r'\d+\s*За[кх]\.\s*505|[0-9 ]+\*',line):continue
  for num in list(foot):
   rx=r'(?<![\d—])'+num+r'(?!\d)'
   if re.search(rx,line):
    key=i*10+int(num)
    line=re.sub(rx,f'{{{{{key}}}}}',line,count=1)
    notes[key]=clean(foot.pop(num))
  first=coords[j][0]-left>9
  if not pars or (first and not pars[-1].endswith('\xad')) or i in [152,153,154,512,513] or (i==476 and 10<=j<=15):
   pars.append(line)
  else:pars[-1]=join(pars[-1],line)
 if foot:print('Unmatched',i,foot.keys())
close()
pages=[]
for ch in chapters:
 pieces=[];used=[];first_page=len(pages)+1
 def save():
  if not pieces:return
  n=len(pages)+1
  pages.append({'title':ch['title'] if n==first_page else ch['title']+' (продолжение)','content':'\n'.join(f'<p id="ayl-yoga-{n}-{j}">'+p+'</p>' for j,p in enumerate(pieces,1)),'notes':used.copy()})
  pieces.clear();used.clear()
 for s in ch['paragraphs']:
  if sum(map(len,pieces))>12000:save()
  s=escape(clean(s).replace('\xad',''),quote=False)
  for m in re.findall(r'{{(\d+)}}',s):
   num=len(used)+1
   used.append({'id':f'docx-{num}','number':num,'label':f'Примечание {num}','text':ch['notes'][int(m)]})
   s=s.replace('{{'+m+'}}',f'<span class="docx-note-ref docx-note-{num}">[{num}]</span>')
  pieces.append(s)
 save()
print(len(chapters),len(pages),sum(len(p['notes']) for p in pages),sum(len(p['content']) for p in pages))
Path('runtime/import/yoga/pages.json').write_text(json.dumps(pages,ensure_ascii=False))
