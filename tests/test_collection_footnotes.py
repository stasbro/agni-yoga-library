import json
import unittest
from pathlib import Path

from collection_footnotes import CollectionFootnotes, _ranges, collection_fallback_excerpt

ROOT = Path(__file__).resolve().parents[1]


class CollectionFootnoteTests(unittest.TestCase):
    def test_real_notes_and_original_years(self):
        data = ROOT/'dist/data'
        footnotes = CollectionFootnotes(data)
        for topic, pid, nums, proof in [
            ('489', '27923', ['101'], 'Закон Причины и Следствия'),
            ('489', '28181', ['57'], 'Алтаир'),
            ('681', '35142', [str(n) for n in range(56,65)], 'Джул Кулл'),
        ]:
            with self.subTest(post=pid):
                posts = json.loads((data/'collections'/f'{topic}.json').read_text())['posts']
                selected = next(p for p in posts if p['id'] == pid)
                for excerpt in selected['excerpts']:
                    footnotes.enrich(excerpt)
                notes = [n for e in selected['excerpts'] for n in e.get('footnotes', ())]
                self.assertEqual([n['number'] for n in notes], nums)
                self.assertIn(proof, notes[0]['text'])
                self.assertEqual(notes[0]['caption'], 'Примечание')
                self.assertIn(f'>{nums[0]}</sup>', ''.join(map(collection_fallback_excerpt, selected['excerpts'])))
                if pid == '28181':
                    self.assertIn('1977', '\n'.join(e.get('plainText', e['text']) for e in selected['excerpts']))
                    self.assertIn('«Лебедь».', '\n'.join(e.get('plainText', e['text']) for e in selected['excerpts']))
        footnotes.close()

    def test_same_number_uses_given_note_and_exact_unique_text(self):
        def markup(value):
            return f'<p>{value}<span class="docx-note-ref docx-note-57">57</span>.</p>'
        for value, note in [('Солнце', 'Алтаир'), ('Текст', 'Другая сноска')]:
            text = '𐍈' + value+'57.'
            notes = [{'id':'docx-57', 'text':note}]
            self.assertEqual(_ranges(text, markup('𐍈'+value), notes)[0]['text'], note)
            self.assertEqual(_ranges(text, markup('𐍈'+value), notes)[0]['start'], len('𐍈'+value))
            self.assertEqual(_ranges(text, markup('𐍈'+value)*2, notes), [])
            self.assertEqual(_ranges(text, f'<p>{text}</p>', notes), [])
