#!/usr/bin/env python3
"""Build a compact search lexicon from the local Russian MorphyNet v1 datasets.
CC BY-SA 3.0, https://github.com/kbatsuren/MorphyNet/tree/main/rus
Mirrors russian_stem() in morphology.php to preserve compatibility with index.
"""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import json, re, zipfile
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'runtime/import/morphynet'
OUT=ROOT/'wp-content/plugins/agni-library/search-lexicon'
RUS=re.compile('[а-яё]+')
VOWEL=re.compile('[аеиоуыэюя]')
@lru_cache(maxsize=200000)
def stem(inp):
    word=inp.lower().replace('ё','е')
    m=VOWEL.search(word)
    if not m:return word
    head,rv=word[:m.end()],word[m.end():]
    v=re.sub(r'(?:ившись|ывшись|ивши|ывши|ив|ыв)$','',rv)
    if v==rv:v=re.sub(r'(?<=[ая])(?:вшись|вши|в)$','',rv)
    if v!=rv:rv=v
    else:
        rv=re.sub(r'(?:ся|сь)$','',rv)
        v=re.sub(r'(?:ими|ыми|его|ого|ему|ому|ее|ие|ые|ое|ей|ий|ый|ой|ем|им|ым|ом|их|ых|ую|юю|ая|яя|ою|ею)$','',rv)
        if v!=rv:rv=re.sub(r'(?<=[ая])(?:ем|нн|вш|ющ|щ)$','',re.sub(r'(?:ивш|ывш|ующ)$','',v))
        else:
            v=re.sub(r'(?:ила|ыла|ена|ейте|уйте|ите|или|ыли|ей|уй|ил|ыл|им|ым|ен|ило|ыло|ено|ят|ует|уют|ит|ыт|ены|ить|ыть|ишь|ую|ю)$','',rv)
            if v==rv:v=re.sub(r'(?<=[ая])(?:ла|на|ете|йте|ли|й|л|ем|н|ло|но|ет|ны|ть|ешь|нно)$','',rv)
            rv=v if v!=rv else re.sub(r'(?:иями|иях|ями|ами|ией|иям|ием|ев|ов|еи|ии|ой|ия|ья|ию|ью|ие|ье|ей|ий|ям|ем|ам|ом|ах|ях|а|я|ы|и|ь|й|о|у|е|ю)$','',rv)
    result=head+re.sub('и$','',rv)
    m=re.search(r'[аеиоуыэюя][^аеиоуыэюя].*?[аеиоуыэюя][^аеиоуыэюя]',result)
    tail=re.search(r'ость?$',result)
    if m and tail and tail.start()>=len(m[0]):result=re.sub(r'ость?$','',result)
    return re.sub('ь$','',re.sub('нн$','н',re.sub('ейше?$','',result)))
def valid(word):return bool(RUS.fullmatch(word)) and len(word)>1
def connect(graph,a,b):
    if a!=b and len(a)>1 and len(b)>1:graph[a].add(b);graph[b].add(a)
deriv=defaultdict(set);forms=defaultdict(set);bases=defaultdict(set)
n=0
with (SOURCE/'rus.derivational.v1.tsv').open() as f:
    for line in f:
        a,b,*_=line.rstrip().lower().split('\t')
        if valid(a) and valid(b):connect(deriv,stem(a),stem(b));n+=1
# Documented supplement for two loanword links absent from MorphyNet.
for a,b in [('космос','космический'),('космология','космологический')]:connect(deriv,stem(a),stem(b))
with zipfile.ZipFile(SOURCE/'rus.inflectional.v1.zip') as z,z.open('rus.inflectional.v1.tsv') as f:
    for line in f:
        fields=line.decode('utf8').rstrip().lower().split('\t')
        if len(fields)<2:continue
        a,b=fields[:2]
        if not valid(a) or not valid(b):continue
        a,b=stem(a),stem(b)
        if a!=b and len(a)>1 and len(b)>1:forms[a].add(b);bases[b].add(a)
keys=set(deriv)|set(forms)|set(bases)
shards=defaultdict(dict)
for key in sorted(keys):
    record={}
    if key in deriv:record['d']=sorted(deriv[key])
    if key in forms:record['f']=sorted(forms[key])
    if key in bases:record['b']=sorted(bases[key])
    shards[ord(key[0])][key]=record
OUT.mkdir(exist_ok=True)
for code,data in shards.items():
    (OUT/f'{code}.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(f'{n:,} derivation records, {len(keys):,} searchable stems, {len(shards)} shards')
for w in ['огонь','огненный','космос','сердце','учение','любовь','любви','сознание','мысль','косметика']:
    k=stem(w);print(w,k,shards[ord(k[0])].get(k))
