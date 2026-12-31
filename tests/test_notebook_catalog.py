import json
import unittest
from pathlib import Path
from notebook_catalog import notebook_entries, render_notebook_catalog, notebook_years

ROOT = Path(__file__).resolve().parents[1]


class NotebookCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / 'dist/catalog.json').read_text())
        cls.routes = json.loads((ROOT / 'dist/routes-manifest.json').read_text())['books']

    def test_dates_are_not_invented_and_spanning_books_keep_one_url(self):
        entries = notebook_entries(self.catalog, self.routes)
        by_number = {entry['number']: entry for entry in entries}
        self.assertEqual(len(entries), len([b for b in self.catalog if b.get('kind')=='archive-notebook']))
        self.assertIn('278', by_number)
        self.assertEqual(by_number['327']['years'], [1929, 1930, 1934])
        self.assertEqual(by_number['304']['years'], [1953, 1954])
        self.assertEqual(by_number['321']['years'], [1954, 1955])
        self.assertEqual(by_number['325.2']['years'], [])
        self.assertTrue(by_number['325.2']['uncertain'])
        self.assertEqual(by_number['325.1']['order'], (1955, 6, 8))
        self.assertLess(entries.index(by_number['305']), entries.index(by_number['304']))
        for entry in entries:
            self.assertTrue((ROOT / 'dist' / entry['url'] / 'index.html').is_file())

    def test_complete_chronology_and_all_public_notebooks(self):
        markup = render_notebook_catalog(self.catalog, self.routes)
        for year in range(1920, 1956):
            self.assertIn(f'<summary>{year}<span>', markup)
        self.assertIn('Неточная датировка', markup)
        self.assertIn('Миры земные и Тонкие', markup)
        for entry in notebook_entries(self.catalog, self.routes):
            self.assertEqual(markup.count('href="' + entry['url'] + '"'), 1 + len(entry['years']) + int(entry['uncertain']))
        self.assertNotIn('{{', markup)
        self.assertNotIn('class="notebook-month"', markup)

    def test_discontinuous_years_and_decades_are_not_fabricated(self):
        self.assertEqual(notebook_years('14.06.1952–29.06.1952, 25.12.1952; 1924'), ([1924,1952],False))
        self.assertEqual(notebook_years('1924, 1937, 1942'), ([1924,1937,1942],False))
        self.assertEqual(notebook_years('24.03.1920–24.02.1922'), ([1920,1921,1922],False))
        self.assertEqual(notebook_years('1950-е'), ([],True))
        self.assertEqual(notebook_years('до 1949'), ([],True))

    def test_metadata_cannot_escape_html_or_json(self):
        catalog = json.loads(json.dumps(self.catalog))
        book = next(book for book in catalog if book['id'] == 85)
        book['archive']['description'] = '</script><img src=x onerror=bad()>'
        book = next(book for book in catalog if book['id'] == 87)
        book['archive']['date'] = '</script><img src=x onerror=bad()>'
        markup = render_notebook_catalog(catalog, self.routes)
        self.assertNotIn('</script><img', markup)
        self.assertIn('&lt;/script&gt;', markup)
        self.assertIn('\\u003c/script>', markup)
