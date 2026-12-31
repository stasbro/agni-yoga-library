import collections
import copy
import hashlib
import html
import json
import re
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as E

from editorial_327 import canonical_markup
from notebook_editorial import format_notebook_markup, notebook_display
from notebook_annotations import extract_inline_notes
from display_dates import display_date
from safe_markup import safe_reading_html
from import_notebook_collection import W, PAGE, plain

ROOT=Path(__file__).resolve().parents[1]


class NotebookEditorialTests(unittest.TestCase):
    def test_brackets_cross_run_boundaries_and_nested_brackets(self):
        source='<p>Св[<em>ами</em>] В[ивекананда] [текст [вложение]] конец</p>'
        result=format_notebook_markup(source)
        self.assertIn('<em><span class="source-bracket">ами</span></em>',result)
        self.assertIn('<span class="source-bracket">[ивекананда]</span>',result)
        self.assertEqual(canonical_markup(source),canonical_markup(result))
        self.assertTrue(result.endswith(' конец</p>'))

    def test_comment_delimiters_urls_and_unmatched_source_brackets(self):
        source='<p>//Редактор <em>уточнил</em>// https://example.org</p><p>Слово.]</p><p>[Без конца</p><p>Следующий абзац</p>'
        result=format_notebook_markup(source)
        self.assertIn('source-editorial-inline',result)
        self.assertIn('<span class="source-bracket">]</span>',result)
        self.assertIn('<p>Следующий абзац</p>',result)
        self.assertEqual(canonical_markup(source),canonical_markup(result))

    def test_display_is_separate_and_keeps_english_and_note_identity(self):
        row={'html':'<p>Е.И.Рерих – [слово]<span class="docx-note-ref docx-note-number docx-note-4">4</span></p>', 'notes':[{'id':'docx-4','html':'<p>"A phrase..." [English]</p>'}]}
        original=copy.deepcopy(row);result=notebook_display(row)
        self.assertEqual(row,original)
        self.assertEqual(result['notes'][0]['id'],'docx-4')
        self.assertTrue(result['notes'][0]['verbatim'])
        self.assertIn('"A phrase..."',result['notes'][0]['html'])
        self.assertIn('Е.\u00a0И.\u00a0Рерих\u00a0—',result['html'])
        self.assertEqual(canonical_markup(row['html']),canonical_markup(result['html']))

    def test_image_and_colour_allowlist_rejects_executable_attributes(self):
        src='assets/notebooks/images/186а/0123456789abcdef0123.png'
        good=safe_reading_html(f'<img class="source-image" src="{src}" onerror="bad()"><span class="docx-color-ff0000 evil">[Текст]</span>')
        self.assertIn('src="'+src+'"',good)
        self.assertNotIn('onerror',good)
        self.assertIn('class="docx-color-ff0000"',good)
        self.assertNotIn('src=',safe_reading_html('<img src="https://untrusted.test/x.png">'))

    def test_entire_new_collection_matches_documents_and_native_notes(self):
        audit=json.loads((ROOT/'NOTEBOOK_COLLECTION_AUDIT.json').read_text())
        catalog={b['id']:b for b in json.loads((ROOT/'dist/catalog.json').read_text())}
        for item in audit['added']:
            with self.subTest(notebook=item['number']):
                book=catalog[item['id']];path=ROOT/'dist'/book['archive']['docx']
                checksums=json.loads((ROOT/'content/document-hashes.json').read_text())[str(book['id'])]
                self.assertEqual(checksums['original'],book['archive']['sourceSHA256'])
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),checksums['public'])
                with zipfile.ZipFile(path) as z:body=E.fromstring(z.read('word/document.xml')).find(W+'body')
                blocks=[b for b in body if b.tag in (W+'p',W+'tbl')]
                original=''.join(plain(b) for b in blocks if not re.fullmatch(r'[-–—_\s]*',plain(b)))
                rows=json.loads((ROOT/'dist/data'/f'{book["id"]}.json').read_text())
                compact=lambda s:re.sub(r'\s+','',s)
                self.assertEqual(compact(original),compact(''.join(r['text'] for r in rows)))
                native=collections.Counter(n.get(W+'id') for n in body.iter(W+'footnoteReference'))
                rendered=collections.Counter(n for r in rows for n in re.findall(r'docx-note-(\d+)"',r['html']))
                self.assertEqual(native,rendered)
                for index,row in enumerate(rows):
                    body,inline=extract_inline_notes(row['html'],index)
                    self.assertEqual(canonical_markup(body),canonical_markup(row['display']['html']))
                    self.assertEqual([n['id'] for n in row['notes']+inline],[n['id'] for n in row['display']['notes']])
                    self.assertEqual(html.unescape(safe_reading_html(row['display']['html'])),html.unescape(row['display']['html']))
                    for before,after in zip(row['notes'],row['display']['notes']):
                        self.assertEqual(canonical_markup(before['html']),canonical_markup(after['html']))
