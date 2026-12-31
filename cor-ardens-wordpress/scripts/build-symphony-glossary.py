#!/usr/bin/env python3
"""Build the contextual glossary from the published Symphony and reader text."""
import argparse
from collections import Counter, defaultdict
from html import unescape
import json
from pathlib import Path
import re
import sqlite3

FAMILIES = {
    'Листы Сада Мории. Зов': ['zov'],
    'Листы Сада Мории. Озарение': ['ozarenie'],
    'Община': ['obshchina'],
    'Знаки Агни Йоги1': ['agni-yoga'],
    'Беспредельность': ['bespredelnost-1', 'bespredelnost-2'],
    'Иерархия': ['ierarkhiya'],
    'Сердце': ['serdtse'],
    'Мир Огненный I': ['mir-ognennyi-1'],
    'Мир Огненный II': ['mir-ognennyi-2'],
    'Мир Огненный III': ['mir-ognennyi-3'],
    'Аум': ['aum'],
    'Братство': ['bratstvo'],
    'Надземное': ['nadzemnoe-1', 'nadzemnoe-2', 'nadzemnoe-3'],
}
VOLUMES = {slug for group in FAMILIES.values() for slug in group}
TOKENS = re.compile(r'[^\W_]+', re.UNICODE)
BLOCK = re.compile(r'<p\s+id="(ayl-simfoniya-agni-yogi-([1-3])-(\d+)-\d+)"[^>]*>(.*?)</p>', re.S)
START = re.compile(r'^(?:<(?:b|strong)>([^<]+)</(?:b|strong)>\s*)?(.*?)\s*[.!?…]{2,}\s+[–—-]\s+(.*)$', re.S)
SINGLE = {'эпиг.':'intro-1', 'пред.':'intro-2'}

def plain(html):
    return ' '.join(unescape(re.sub(r'<[^>]+>', '', html)).split())

def norm(word):
    return word.lower().replace('ё','е')

def tokens(text):
    return tuple(norm(x.group()) for x in TOKENS.finditer(text))

def spans(text, phrase):
    words = list(TOKENS.finditer(text))
    keys = tuple(norm(w.group()) for w in words)
    j = len(phrase)
    for i in range(len(keys)-j+1):
        if keys[i:i+j] == phrase:
            yield text[words[i].start():words[i+j-1].end()]

def read_notes(db):
    sections = defaultdict(list)
    for caption, html in db.execute("""
        SELECT post_title,post_content FROM wp_posts
        WHERE post_type='ayl_page' AND post_status='publish'
          AND post_name LIKE 'simfoniya-agni-yogi-%'
          AND post_title LIKE '%Словарь-путеводитель%'
        ORDER BY post_parent,menu_order,ID
    """):
        family = caption.split(' · ')[0]
        if family in FAMILIES:
            sections[family].extend(BLOCK.findall(html))
    for family, blocks in sections.items():
        note = None
        for anchor, volume, page, html in blocks:
            match = START.match(html)
            # Edition headings are not comment continuation.
            if plain(html) == 'Словарь-путеводитель':
                continue
            if match and (match[1] or plain(match[2]).startswith(('...', '…'))):
                if note:
                    yield note
                label, quote, definition = match.groups()
                note = [family, plain(label or ''), plain(quote), volume, page, anchor, [plain(definition)]]
            elif re.match(r'\s*<(?:b|strong)>.*?§\s*\d+', html):
                if note:
                    yield note
                note = None
            elif note:
                part = plain(html)
                if part:
                    note[-1].append(part)
        if note:
            yield note

def choose_reader(books, label, quote):
    # Prefer the cited § or Part/Chapter/Paragraph; require a lexical match too.
    number = re.search(r'§\s*(\d+)', label)
    part = re.search(r'Часть\s+([IVX]+)\s*[,\.]\s*([IVX]+)\s*[,\.]\s*(\d+)', label, re.I)
    targeted = None
    if number:
        targeted = lambda row: row[1] == number[1]
    elif part:
        end = '-'.join(part.groups()).lower()
        targeted = lambda row: row[0] == 'ozarenie-'+end
    elif label.lower() in SINGLE:
        targeted = lambda row: row[0].endswith(SINGLE[label.lower()])
    # Editorial ellipses split the citation; use its longest literal portions.
    phrases = sorted({tokens(x) for x in re.split(r'\.{2,}|…', quote) if tokens(x)},key=lambda v:(-len(v),v))
    for use_target in (True, False):
        if use_target and targeted is None:
            continue
        pool = ([row for row in books if targeted(row)] if use_target else books)
        for phrase in phrases:
            if len(phrase) < (1 if use_target else 4):
                continue
            needle = ' '+' '.join(phrase)+' '
            matched = [row for row in pool if needle in row[2]]
            if len(matched)==1:
                return matched[0],phrase
    return None, None

def note_entry(row, phrase, note):
    _, _, _, nodes = row
    _, _, _, volume, page, anchor, lines = note
    forms = list(dict.fromkeys(span for n in nodes for span in spans(n,phrase)))
    forms = [s for s in forms if len(s)<=180]
    if not forms:
        return None
    definition = lines[0]
    title = forms[0]
    # Prefer a short explicit headword from the dictionary when it occurs verbatim.
    candidate = re.split(r'\s+[–—]\s+', definition, maxsplit=1)
    clean = re.sub(r'\s*\(.*\)$','',candidate[0]).strip(' «»')
    if len(candidate)==2 and 1<=len(tokens(clean))<=5 and len(clean)<=55:
        for lemma in re.split(r'\s*,\s*',clean):
            tt = tokens(lemma)
            # Only use the lemma if it is also part of the quoted passage.
            if tt and any(phrase[i:i+len(tt)]==tt for i in range(len(phrase))):
                title = lemma
                forms = list(dict.fromkeys(span for n in nodes for span in spans(n,tt)))
                # Retain translation/etymology when included in the source head.
                if norm(candidate[0])==norm(lemma):
                    definition = candidate[1]
                break
    title = title[0].upper()+title[1:]
    return dict(title=title, forms=forms, text='\n\n'.join([definition,*lines[1:]]),
                sourceLabel=f'«Симфония Агни Йоги», том {"I"*int(volume)} · стр. {page}',
                path=f'/books/simfoniya-agni-yogi-{volume}/{page}/#{anchor}')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('database',type=Path)
    ap.add_argument('output',type=Path)
    args = ap.parse_args()
    db = sqlite3.connect(args.database.resolve().as_uri()+'?immutable=1')
    by_volume = defaultdict(list)
    output = {slug:{} for slug in sorted(VOLUMES)}
    count = Counter()
    for volume, slug, label, html in db.execute("""
        SELECT b.post_name,p.post_name,m.meta_value,p.post_content
        FROM wp_posts p JOIN wp_posts b ON b.ID=p.post_parent
        JOIN wp_postmeta m ON m.post_id=p.ID AND m.meta_key='_ayl_label'
        WHERE p.post_type='ayl_page' AND p.post_status='publish'
        AND b.post_type='ayl_book' AND b.post_status='publish'
        AND b.post_name IN (""" + ','.join('?' for _ in VOLUMES) + ')',tuple(sorted(VOLUMES))):
        # Candidate text runs are separate so the client can mark one DOM text node.
        eligible = re.sub(r'<(a|sup|code|pre|script|style)\b[^>]*>.*?</\1\s*>',' ',html,flags=re.I|re.S)
        nodes = [plain(x) for x in re.split(r'<[^>]+>',eligible) if plain(x)]
        by_volume[volume].append((slug,label,' '+' '.join(tokens(plain(eligible)))+' ',nodes))
    for note in read_notes(db):
        family,label,quote,volume,page,anchor,lines = note
        group = FAMILIES[family]
        rows = [(v,*r) for v in group for r in by_volume[v]]
        matched, phrase = choose_reader([r[1:] for r in rows],label,quote)
        if not matched:
            count['unmatched']+=1
            continue
        v = next(v for v,slug,*_ in rows if slug==matched[0])
        entry = note_entry(matched,phrase,note)
        if entry:
            output[v].setdefault(matched[0],[]).append(entry)
        else:
            count['no single text run']+=1
    for v, pages in output.items():
        print(v,len(pages),sum(map(len,pages.values())))
    print(dict(count))
    assert all(output.values()), 'Every Agni Yoga volume should have some verified matches'
    args.output.mkdir(parents=True,exist_ok=True)
    for volume, entries in output.items():
        (args.output / (volume+'.json')).write_text(
            json.dumps(entries, ensure_ascii=False, separators=(',',':'))+'\n', encoding='utf-8')

if __name__ == '__main__':
    main()

