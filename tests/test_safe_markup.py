import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safe_markup import safe_reading_html

class SafeMarkupTest(unittest.TestCase):
    def test_source_markup_and_paragraphs_survive(self):
        source = '<p class="verse">Первая строка<br>Вторая строка</p><hr class="notebook-rule"><p><strong>Заголовок</strong></p>'
        self.assertEqual(safe_reading_html(source), source)

    def test_scripts_handlers_and_unsafe_links_removed(self):
        source = '<p onclick="alert(1)">Текст<script>alert(2)</script><svg onload="alert(3)"></svg><a href="java&#10;script:alert(4)">ссылка</a></p>'
        self.assertEqual(safe_reading_html(source), '<p>Текст<a>ссылка</a></p>')
        self.assertEqual(safe_reading_html('<iframe src="https://example.test">hidden</iframe>'), '')

    def test_links_keep_text_without_active_schemes(self):
        for href in ('javascript:alert(1)', 'data:text/html,x', '//example.test', '\\\\example.test'):
            self.assertNotIn('href=', safe_reading_html('<a href="'+href+'">читать</a>'))
        self.assertIn('href="#read/67/2"', safe_reading_html('<a href="#read/67/2">читать</a>'))

if __name__ == '__main__': unittest.main()
