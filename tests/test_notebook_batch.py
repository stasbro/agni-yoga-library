"""Compare every batch transcription with the supplied, immutable DOCX."""
import collections
import html
import json
import re
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from safe_markup import safe_reading_html

ROOT = Path(__file__).resolve().parents[1]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
NUMBERS = ('304', '305', '307', '308', '309', '310', '312', '313', '314',
           '315', '317', '318', '319', '320', '321', '322', '323', '324', '325.2')


def text(node):
    return ''.join(n.text or '' for n in node.iter(W + 't'))


def compact(value):
    return re.sub(r'\s+', '', value)


class NotebookBatchTests(unittest.TestCase):
    def test_all_sources_text_note_positions_colours_and_downloads(self):
        catalog = json.loads((ROOT / 'dist/catalog.json').read_text())
        for number in NUMBERS:
            with self.subTest(number=number):
                book = next(b for b in catalog if b.get('archive', {}).get('archiveNumber') == number)
                rows = json.loads((ROOT / 'dist/data' / f'{book["id"]}.json').read_text())
                source = next((ROOT / 'sources/notebooks').glob(f'Тетр. {number} *'))
                checksums = json.loads((ROOT / 'content/document-hashes.json').read_text())[str(book['id'])]
                self.assertEqual(__import__('hashlib').sha256(source.read_bytes()).hexdigest(), checksums['public'])
                self.assertEqual(source.read_bytes(), (ROOT / 'dist' / book['archive']['docx']).read_bytes())
                with zipfile.ZipFile(source) as doc:
                    body = ET.fromstring(doc.read('word/document.xml')).find(W + 'body')
                    reading = []
                    started = False
                    for block in body:
                        if started and block.tag in (W + 'p', W + 'tbl'):
                            reading.append(block)
                        if text(block).startswith('Примечания и дополнения'):
                            started = True
                    original = ''.join(text(b) for b in reading
                                       if not text(b).startswith('Разворот ')
                                       and not re.fullmatch(r'[-–—_\s]*', text(b)))
                    actual = ''.join(re.sub(r'^Разворот[^\n]*(?:\n+|$)', '', row['text']) for row in rows)
                    self.assertEqual(compact(original), compact(actual))
                    markers = [text(b).strip() for b in reading if text(b).startswith('Разворот ')]
                    self.assertEqual([row['spread'] for row in rows], markers)
                    self.assertEqual([row['readingOrder'] for row in rows], list(range(len(rows))))
                    self.assertTrue(all(not row['omitFromReader'] for row in rows))
                    self.assertTrue(all(row['tocTitle'] != row['title'] for row in rows))
                    markup = ''.join(row['html'] for row in rows)
                    expected_refs = collections.Counter(n.get(W + 'id') for n in body.iter(W + 'footnoteReference'))
                    self.assertEqual(expected_refs, collections.Counter(re.findall(r'docx-note-number docx-note-(\d+)', markup)))
                    anchored = re.sub(r'<span class="docx-note-ref docx-note-number docx-note-(\d+)">\d+</span>',
                                      lambda match: '⟦' + match[1] + '⟧', markup)
                    anchored = compact(html.unescape(re.sub('<[^>]+>', '', anchored)))
                    for paragraph in body.iter(W + 'p'):
                        if not list(paragraph.iter(W + 'footnoteReference')):
                            continue
                        expected = ''.join((n.text or '') if n.tag == W + 't' else '⟦' + n.get(W + 'id') + '⟧'
                                           if n.tag == W + 'footnoteReference' else '' for n in paragraph.iter())
                        self.assertIn(compact(expected), anchored)
                    for row in rows:
                        self.assertEqual(html.unescape(safe_reading_html(row['html'])), html.unescape(row['html']))
                        for note in row['notes']:
                            self.assertTrue(note['numbered'])
                            self.assertEqual(html.unescape(safe_reading_html(note['html'])), html.unescape(note['html']))
                    for code, css in [('FF0000', 'docx-red'), ('000099', 'docx-navy'),
                                      ('333399', 'docx-indigo'), ('7F7F7F', 'docx-gray'),
                                      ('115098', 'docx-deep-blue'), ('28313F', 'docx-ink')]:
                        expected = sum(bool(text(run)) and run.find(W + 'rPr/' + W + 'color') is not None
                                       and run.find(W + 'rPr/' + W + 'color').get(W + 'val') == code
                                       for b in reading for run in b.iter(W + 'r'))
                        self.assertEqual(expected, markup.count('class="' + css + '"'))
                    self.assertFalse(list(body.iter(W + 'endnoteReference')), 'Unsupported endnotes need review')

    def test_exceptional_source_numbering_and_routes(self):
        catalog = json.loads((ROOT / 'dist/catalog.json').read_text())
        routes = json.loads((ROOT / 'dist/routes-manifest.json').read_text())['books']
        by_number = {b['archive']['archiveNumber']: b for b in catalog if b.get('archive')}

        def rows(number):
            return json.loads((ROOT / 'dist/data' / f'{by_number[number]["id"]}.json').read_text())

        self.assertEqual([r['navLabel'] for r in rows('310')][-7:], ['29–51', '52', '53', '57', '56', '55', '54'])
        labels = [r['navLabel'] for r in rows('314')]
        self.assertEqual(labels[19:23], ['20', '20а', '21', '22'])
        self.assertIn('intro-20a', routes[str(by_number['314']['id'])]['parts'])
        self.assertEqual([r['navLabel'] for r in rows('325.2')], ['67', '68', '69'])
        self.assertEqual(routes[str(by_number['325.2']['id'])]['parts'], ['intro-67', 'intro-68', 'intro-69'])
        self.assertEqual(rows('305')[-1]['navLabel'], '11–187')
        self.assertEqual(rows('320')[-1]['navLabel'], '6–10')
        strike_markup = ''.join(row['html'] for row in rows('322'))
        self.assertEqual(strike_markup.count('class="docx-strike"'), 2)
        self.assertIn('class="docx-strike">яро</span>', strike_markup)
        cyan_notes = ''.join(note['html'] for row in rows('313') for note in row['notes'])
        self.assertEqual(cyan_notes.count('class="docx-cyan"'), 2)
        for number in NUMBERS:
            route = routes[str(by_number[number]['id'])]
            for part in route['parts']:
                self.assertTrue((ROOT / 'dist/books' / route['slug'] / part / 'index.html').is_file())


if __name__ == '__main__':
    unittest.main()
