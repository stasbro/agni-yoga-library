import copy
import html
import json
import re
import unittest
from pathlib import Path

from editorial_327 import editorial_327, canonical_markup
from safe_markup import safe_reading_html

ROOT = Path(__file__).resolve().parents[1]

class Editorial327Test(unittest.TestCase):
    def setUp(self):
        self.row = json.loads((ROOT / 'dist/data/85.json').read_text())[2]

    def test_display_edition_preserves_source_and_all_content(self):
        original = copy.deepcopy(self.row)
        after = editorial_327(self.row)['after']
        self.assertEqual(self.row, original)
        self.assertEqual(canonical_markup(after['html']), canonical_markup(original['html']))
        self.assertEqual([n['id'] for n in after['notes']], [n['id'] for n in original['notes']])
        for before, note in zip(original['notes'], after['notes']):
            self.assertEqual(note['number'], before['number'])
            self.assertEqual(canonical_markup(note['html']), canonical_markup(before['html']))
            self.assertEqual(canonical_markup(note['text']), canonical_markup(before['text']))

    def test_every_anchor_and_source_delimiter_survives(self):
        after = editorial_327(self.row)['after']
        self.assertEqual(re.findall(r'docx-note-(\d+)"', after['html']),
                         re.findall(r'docx-note-(\d+)"', self.row['html']))
        self.assertIn('Св[ами] В[ивекананда]', after['html'])
        self.assertIn('.]<span class="docx-note-ref docx-note-number docx-note-5">5</span>', after['html'])
        self.assertEqual(after['html'].count('//'), 2)
        for number in (2, 3, 6):
            self.assertIn(f'docx-note-{number}">{number}</span>.</p>', after['html'])
        self.assertTrue(after['html'].endswith('Современным наукам женщины должны учиться, но</p>'))
        self.assertEqual(after['notes'][3]['text'], self.row['notes'][3]['text'])

    def test_editorial_classes_are_allowed_but_unsafe_markup_is_not(self):
        after = editorial_327(self.row)['after']
        self.assertEqual(safe_reading_html(after['html']), after['html'])
        for note in after['notes']:
            self.assertEqual(html.unescape(safe_reading_html(note['html'])), html.unescape(note['html']))
        self.assertNotIn('onclick', safe_reading_html('<p class="source-reference" onclick="bad()">Дата</p>'))

