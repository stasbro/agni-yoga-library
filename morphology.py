"""Conservative Russian Snowball-style suffix normalization for library search."""
import re,functools
VOWELS='аеиоуыэюя'
@functools.lru_cache(maxsize=200000)
def stem(word):
 word=word.lower().replace('ё','е');m=re.search('['+VOWELS+']',word)
 if not m:return word
 head,rv=word[:m.end()],word[m.end():]
 def drop(pattern,value):return re.sub('(?:'+pattern+')$','',value)
 value=drop('ившись|ывшись|ивши|ывши|ив|ыв',rv)
 if value==rv:value=re.sub('(?<=[ая])(?:вшись|вши|в)$','',rv)
 if value!=rv:rv=value
 else:
  rv=drop('ся|сь',rv);value=drop('ими|ыми|его|ого|ему|ому|ее|ие|ые|ое|ей|ий|ый|ой|ем|им|ым|ом|их|ых|ую|юю|ая|яя|ою|ею',rv)
  if value!=rv:rv=drop('ивш|ывш|ующ',value);rv=re.sub('(?<=[ая])(?:ем|нн|вш|ющ|щ)$','',rv)
  else:
   value=drop('ила|ыла|ена|ейте|уйте|ите|или|ыли|ей|уй|ил|ыл|им|ым|ен|ило|ыло|ено|ят|ует|уют|ит|ыт|ены|ить|ыть|ишь|ую|ю',rv)
   if value==rv:value=re.sub('(?<=[ая])(?:ла|на|ете|йте|ли|й|л|ем|н|ло|но|ет|ны|ть|ешь|нно)$','',rv)
   rv=value if value!=rv else drop('иями|иях|ями|ами|ией|иям|ием|ев|ов|еи|ии|ой|ия|ья|ию|ью|ие|ье|ей|ий|ям|ем|ам|ом|ах|ях|а|я|ы|и|ь|й|о|у|е|ю',rv)
 rv=drop('и',rv);result=head+rv
 r2=re.search('['+VOWELS+'][^'+VOWELS+'].*?['+VOWELS+'][^'+VOWELS+']',result)
 if r2 and result.endswith(('ость','ост')) and len(result)-(4 if result.endswith('ость') else 3)>=r2.end():result=re.sub('ость?$','',result)
 result=re.sub('ейше?','',result) if result.endswith(('ейш','ейше')) else result
 result=re.sub('нн$','н',result);return re.sub('ь$','',result)
def words(text):return re.findall(r'[а-яёa-z0-9_]+',text.lower())
def match_score(text,query):
 terms=words(query);tokens=words(text)
 if not terms:return 0
 originals=set(tokens);stems={stem(x) for x in tokens};score=0
 for term in terms:
  root=stem(term)
  if term in originals:score+=30
  elif root in stems:score+=15
  elif len(root)>=3 and any(x.startswith(root) for x in stems):score+=5
  else:return 0
 return score+(100 if query.lower().replace('ё','е') in text.lower().replace('ё','е') else 0)
