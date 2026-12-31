"""Restore numbered notes only where an excerpt matches its own notebook row."""
import html
import json
import re
from functools import lru_cache
from html.parser import HTMLParser

_DASHES = str.maketrans('‐‑–—−', '-----')
_GAP = re.compile(r'\[\s*(?:…|\.{3})\s*\]')
_NOTE_CLASS = re.compile(r'docx-note-(\d+)')
_VOID = frozenset(('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
                  'link', 'meta', 'param', 'source', 'track', 'wbr'))


def _normalized(text):
    return ''.join(c for c in text.translate(_DASHES) if not c.isspace())


class _MarkedRow(HTMLParser):
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.chunks = []
        self.length = 0
        self.markers = []
        self.feed(markup)
        self.close()
        self.text = ''.join(self.chunks)

    def handle_starttag(self, tag, attrs):
        if tag not in _VOID:
            classes = (dict(attrs).get('class') or '').split()
            number = next((m.group(1) for name in classes
                           if (m := _NOTE_CLASS.fullmatch(name))), None)
            self.stack.append((tag, self.length, number if 'docx-note-ref' in classes else None))

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                for _, start, number in self.stack[i:]:
                    if number and self.length - start == len(number):
                        self.markers.append((start, self.length, number))
                del self.stack[i:]
                break

    def handle_data(self, data):
        text = _normalized(data)
        self.chunks.append(text)
        self.length += len(text)


def _ranges(text, markup, notes):
    parsed = markup if isinstance(markup, _MarkedRow) else _MarkedRow(markup)
    if not parsed.markers:
        return []
    ranges = []
    by_id = {n.get('id'): n for n in notes if isinstance(n, dict)}
    start = 0
    for gap in [*list(_GAP.finditer(text)), None]:
        end = gap.start() if gap else len(text)
        piece = text[start:end]
        folded = _normalized(piece)
        source_at = parsed.text.find(folded) if folded else -1
        if source_at >= 0 and parsed.text.find(folded, source_at+1) < 0:
            contained = [(a-source_at, b-source_at, number)
                         for a,b,number in parsed.markers
                         if source_at <= a < b <= source_at+len(folded)]
            if contained:
                offsets = [i+start for i,c in enumerate(piece) if not c.isspace()]
                for a,b,number in contained:
                    left, right = offsets[a], offsets[b-1]+1
                    note = by_id.get('docx-'+number)
                    if text[left:right] == number and note and (note.get('text') or note.get('html')):
                        ranges.append({
                            'start': left, 'end': right, 'number': number,
                            'label': 'Примечание '+number,
                            'caption': note.get('caption') or 'Примечание',
                            'numbered': True, 'verbatim': True,
                            'text': note.get('text', ''),
                            **({'html': note['html']} if note.get('html') else {}),
                        })
        start = gap.end() if gap else len(text)
    return sorted(ranges, key=lambda n: n['start'])


def _clean_text(text, notes):
    out = []
    start = 0
    for note in notes:
        left, right = note['start'], note['end']
        chunk = text[start:left]
        if text[right:right+1] and text[right:right+1] in ',.;:!?»”)]':
            chunk = chunk.rstrip(' \t\u00a0\u202f')
        out.append(chunk)
        start = right
    return ''.join(out) + text[start:]


class CollectionFootnotes:
    def __init__(self, data):
        self.data = data

    @lru_cache(maxsize=48)
    def _book(self, book):
        try:
            rows = json.loads((self.data / f'{book}.json').read_text())
        except FileNotFoundError:
            return []
        return rows if isinstance(rows, list) else []

    @lru_cache(maxsize=16000)
    def _source(self, book, index):
        rows = self._book(book)
        if not 0 <= index < len(rows) or not isinstance(rows[index], dict):
            return None
        row = rows[index]
        display = row.get('display') or {}
        markup = display.get('html') or row.get('html') or ''
        notes = display.get('notes', row.get('notes')) or []
        return (_MarkedRow(markup), notes) if 'docx-note-ref' in markup and notes else None

    def enrich(self, excerpt):
        if ('bookId' not in excerpt or 'row' not in excerpt or not excerpt.get('path')
                or not re.search(r'\d', excerpt.get('text', ''))):
            return
        source = self._source(excerpt['bookId'], excerpt['row'])
        if source is None:
            return
        notes = _ranges(excerpt['text'], *source)
        if notes:
            excerpt['footnotes'] = notes
            excerpt['plainText'] = _clean_text(excerpt['text'], notes)

    def close(self):
        # lru_cache is attached to method definitions; release per-build source rows.
        self._source.cache_clear()
        self._book.cache_clear()


def collection_fallback_excerpt(excerpt):
    text = excerpt['text']
    chunks = []
    start = 0
    for note in excerpt.get('footnotes', ()):
        left, right = note['start'], note['end']
        if left < start or text[left:right] != note['number']:
            continue
        chunks.append(html.escape(text[start:left]))
        chunks.append(f'<sup aria-label="Примечание {note["number"]}">{note["number"]}</sup>')
        start = right
    chunks.append(html.escape(text[start:]))
    return '<p>' + ''.join(chunks).replace('\n\n', '</p><p>').replace('\n', '<br>') + '</p>'
