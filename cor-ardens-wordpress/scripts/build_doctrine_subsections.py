#!/usr/bin/env python3
"""Map each printed Secret Doctrine contents topic to a verified paragraph.

Use the local library's existing HTML, not a parallel translation. A topical
index line may not be a heading in the book; its own printed outline anchor
is the reversible fallback, never a guessed body location.
"""
from collections import defaultdict
from html import unescape
import json
from pathlib import Path
import re
import sqlite3

root = Path(__file__).resolve().parents[1]
manifest = root / 'wp-content/themes/cor-ardens/parts/doctrine-contents.json'
output = manifest.with_name('doctrine-subsections.json')
db_path = next((root / 'runtime/site/wp-content/database').glob('*/.ht.sqlite'))
db = sqlite3.connect(db_path.as_uri() + '?immutable=1', uri=True)
chapters = json.loads(manifest.read_text())
query = """
SELECT b.post_name, p.menu_order, p.post_content
FROM wp_posts p JOIN wp_posts b ON p.post_parent = b.ID
WHERE b.post_type = 'ayl_book' AND p.post_type = 'ayl_page'
  AND p.post_status = 'publish' AND b.post_name GLOB 'taynaya-doktrina-?-?'
ORDER BY p.menu_order
"""
blocks = defaultdict(dict)

def plain(raw):
    return ' '.join(unescape(re.sub(r'<[^>]*>', '', raw)).split())

def key(text):
    return ''.join(ch for ch in text.lower().replace('ё', 'е') if ch.isalnum())

def sequence(text, word):
    m = re.match(r'^' + word + r'\s+([IVXLCDM]+)(?=\W|$)', text, re.I)
    return m[1].upper() if m else None

for slug, number, body in db.execute(query):
    paras = re.findall(r'<p\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</p>', body, re.S)
    blocks[slug][number] = {int(a.rsplit('-',1)[1]): (a, plain(t)) for a, t in paras}

# First/last paragraphs are actual contents, not dedication, printed separator,
# epigraph or body after the printed list. Part I of each tome uses its own layout.
bounds = {
    'taynaya-doktrina-1-1': (2,4,165),
    'taynaya-doktrina-1-2': (1,14,144),
    'taynaya-doktrina-1-3': (1,17,167),
    'taynaya-doktrina-2-1': (1,13,302),
    'taynaya-doktrina-2-2': (1,15,156),
    'taynaya-doktrina-2-3': (1,17,123),
}
# Independently checked against the reading text, including the actual comment subjects.
manual = {
    'taynaya-doktrina-1-1': {
        19:(16,1), 20:(23,1), 21:(24,3), 22:(26,4), 23:(28,3),
        24:(29,3), 25:(30,2), 26:(31,5), 27:(31,7),
        34:(37,3), 72:(62,11), 101:(73,22),
    },
    'taynaya-doktrina-1-2': {23:(5,1), 24:(5,12), 87:(24,8)},
    'taynaya-doktrina-1-3': {83:(22,13), 103:(29,5), 152:(43,5)},
    'taynaya-doktrina-2-1': {23:(5,1), 24:(13,1), 39:(20,7), 206:(89,12), 210:(90,29)},
    'taynaya-doktrina-2-2': {34:(8,5), 50:(13,9), 94:(26,12)},
    'taynaya-doktrina-2-3': {43:(11,2), 83:(24,16), 109:(32,13)},
}
specials = {
    'taynaya-doktrina-1-1': {
        4:'Введение', 9:'Пролог (Proem)', 151:'Итог', 161:'Несколько оккультных афоризмов',
    },
    'taynaya-doktrina-2-1': {13:'Предварительные заметки',297:'Заключение'},
}
result = {}
for slug, rows in chapters.items():
    printed, first, last = bounds[slug]
    ordered = [(int(a), b, c, level) for a,b,c,level in rows]
    declared_parent = {}
    current = None
    for i in range(first,last+1):
        src_anchor, title = blocks[slug][printed][i]
        if not title or not any(c.isalpha() for c in title):
            continue
        number = sequence(title,'станца')
        division = sequence(title,'отдел')
        boundary = specials.get(slug,{}).get(i)
        if boundary or number or division:
            def matches(row):
                label = row[2]
                return ((boundary and key(label)==key(boundary))
                        or (number and sequence(label,'станца')==number)
                        or (division and sequence(label,'отдел')==division))
            parent = next((r for r in ordered if matches(r)),None)
            assert parent and parent[1], (slug,title)
            current = parent
            continue
        if slug=='taynaya-doktrina-2-1' and i in (20,21):
            current=None
            continue
        if not current:
            continue
        owner_page, owner_anchor, owner_title, _ = current
        if i>first:
            previous_title=blocks[slug][printed][i-1][1]
            if sequence(previous_title,'отдел'):
                continue
            if sequence(previous_title,'станца') and ' · ' in owner_title and key(title)==key(owner_title.split(' · ',1)[1]):
                continue
            if sequence(previous_title,'станца'):
                # In tome II, these exact printed subtitles are already shown on
                # the verified *commentary* rows, even if the verse row is shorter.
                same_number=sequence(owner_title,'станца')
                if any(sequence(t,'станца')==same_number and ' · ' in t and key(t.split(' · ',1)[1])==key(title) for _,_,t,_ in ordered):
                    continue
        if slug=='taynaya-doktrina-1-1' and i==99:
            title=title.removesuffix(' 224') # Printed folio, not part of the title.
        stop = next((page for page, a, _,_ in ordered if page>owner_page), max(blocks[slug])+1)
        # The printed topics under stanza number typically describe commentary,
        # which comes after all verses as a separately linked part.
        roman=sequence(owner_title,'станца')
        windows=[(owner_page,stop)]
        if roman:
            alternate=next((r for r in ordered if r[0]>owner_page and sequence(r[2],'станца')==roman),None)
            if alternate:
                next_comment=next((r[0] for r in ordered if r[0]>alternate[0] and sequence(r[2],'станца')),None)
                if not next_comment:
                    next_comment=next((r[0] for r in ordered if r[0]>alternate[0]),max(blocks[slug])+1)
                windows.append((alternate[0],next_comment))
        hits=set()
        for start,end in windows:
            for p in range(start,end):
                if p==printed:
                    continue
                for k,(anchor,text) in blocks[slug].get(p,{}).items():
                    if key(text)==key(title):
                        hits.add((p,k))
        direct=manual.get(slug,{}).get(i)
        if not direct and len(hits)==1:
            direct=hits.pop()
        if direct:
            pg, idx=direct
            target, _=blocks[slug][pg][idx]
        else:
            pg, target=printed,src_anchor
        declared_parent.setdefault(owner_anchor,[]).append([title,str(pg),target,bool(direct)])
    for owner, children in declared_parent.items():
        assert children and owner in {r[1] for r in ordered}, (slug,owner)
    result[slug]=declared_parent
    all_rows = [row for inside in declared_parent.values() for row in inside]
    print(slug, len(declared_parent), len(all_rows), sum(r[3] for r in all_rows))
output.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')

