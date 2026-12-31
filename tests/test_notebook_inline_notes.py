import unittest
from notebook_annotations import extract_inline_notes,plain
from notebook_editorial import format_notebook_markup
from display_dates import display_date


class InlineNotesTests(unittest.TestCase):
    def test_definition_is_anchored_on_word_and_removed_from_bottom(self):
        original='<p>Связана с <span class="docx-red">Дуккар</span><span>*?</span></p><p><u>Примечание редактора</u></p><p>*Дуккар – пояснение [тиб.].</p>'
        body,notes=extract_inline_notes(original,6)
        self.assertEqual(len(notes),1)
        self.assertEqual(notes[0]['label'],'Дуккар')
        self.assertIn('>Дуккар</span>',body)
        self.assertNotIn('Примечание редактора',body)
        self.assertNotIn('*',body)
        self.assertEqual(notes[0]['text'],'Дуккар – пояснение [тиб.].')
        self.assertIn('docx-note-1006000',body)
        self.assertIn('*Дуккар',original)

    def test_statement_star_and_multiple_star_notes_keep_content(self):
        original='<p>Один.* Второй.**</p><p>Примечания редактора</p><p>* Первая заметка.</p><p>** Вторая заметка.</p>'
        body,notes=extract_inline_notes(original,4)
        self.assertEqual([n['sourceMarker'] for n in notes],['*','**'])
        self.assertEqual([n['text'] for n in notes],['Первая заметка.','Вторая заметка.'])
        self.assertNotIn('заметка',body)
        self.assertIn('Один.',body)

    def test_ambiguous_note_stays_visible(self):
        source='<p>Первый* Второй*</p><p>Примечание редактора</p><p>* Уточнение.</p>'
        self.assertEqual(extract_inline_notes(source),(source,[]))

    def test_quotes_across_runs_and_english_original(self):
        source='<p>Он сказал: "Новая <em>книга</em>". "English title". «Внутри "слово"».</p>'
        result=format_notebook_markup(source)
        self.assertIn('«Новая',result)
        self.assertIn('книга</em>»',result)
        self.assertIn('"English title"',result)
        self.assertIn('„слово“',result)
        self.assertEqual(result,format_notebook_markup(result))

    def test_display_dates_are_idempotent_and_notebook_dates_unchanged(self):
        cases={'16.11.1949':'16 ноября 1949 г.','1949–1951':'1949-1951 гг.','1920–1944 годы':'1920-1944 гг.','1990 году':'1990 г.','1950-е':'1950-е','© 2026':'© 2026','16 ноября 1949 г.':'16 ноября 1949 г.'}
        for source,expected in cases.items():
            self.assertEqual(display_date(source),expected)
            self.assertEqual(display_date(expected),expected)
        self.assertIn('16.11.1949',format_notebook_markup('<p>16.11.1949</p>'))

    def test_dashes_across_runs_do_not_erase_existing_nonbreaking_dashes(self):
        from editorial_327 import canonical_markup
        sources=['<p>Слово — слово.</p>','<p>Слово\u00a0— слово.</p>','<p>Слово\u2009— слово.</p>','<p><em>Слово -</em><span> слово.</span></p>']
        for source in sources:
            result=format_notebook_markup(source)
            self.assertIn('—',result)
            self.assertEqual(canonical_markup(source),canonical_markup(result))
            self.assertEqual(result,format_notebook_markup(result))
        self.assertEqual(format_notebook_markup('<p>1949 - 1951</p>'),'<p>1949 - 1951</p>')
