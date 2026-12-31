import copy,json,unittest
from pathlib import Path
from notebook_catalog import notebook_entries,render_notebook_catalog,SECTION_ASSIGNMENTS
ROOT=Path(__file__).resolve().parents[1]
class NotebookNavigationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.catalog=json.loads((ROOT/'dist/catalog.json').read_text());cls.routes=json.loads((ROOT/'dist/routes-manifest.json').read_text())['books']
 def test_metadata_index_has_every_notebook_and_stable_reading_urls(self):
  rows=notebook_entries(self.catalog,self.routes)
  self.assertEqual(len(rows),276);self.assertEqual(len({r['id'] for r in rows}),276)
  for row in rows:
   self.assertIn(row['number'],SECTION_ASSIGNMENTS);self.assertTrue(row['displayDate']);self.assertTrue(row['subtitle'])
   self.assertTrue((ROOT/'dist'/row['url']/'index.html').is_file())
 def test_catalogue_precedes_archive_history_and_years_have_one_level(self):
  markup=render_notebook_catalog(self.catalog,self.routes)
  self.assertLess(markup.index('notebook-catalog-browser'),markup.index('id="notebook-about"'))
  self.assertNotIn('1920–1922',markup);self.assertNotIn('class="notebook-month"',markup)
  for year in range(1920,1956):self.assertIn(f'<summary>{year}<span>',markup)
 def test_changing_dates_does_not_reclassify_content(self):
  catalog=copy.deepcopy(self.catalog);book=next(b for b in catalog if b.get('kind')=='archive-notebook' and b['archive']['archiveNumber']=='34');book['archive']['date']='1954'
  entry=next(e for e in notebook_entries(catalog,self.routes) if e['number']=='34')
  self.assertEqual(entry['section'],SECTION_ASSIGNMENTS['34']);self.assertEqual(entry['years'],[1954])
 def test_duplicate_membership_never_duplicates_source_urls(self):
  rows=notebook_entries(self.catalog,self.routes);entry=next(e for e in rows if e['number']=='327')
  self.assertEqual(entry['years'],[1929,1930,1934]);self.assertEqual(entry['url'],'books/tetrad-327/intro-3/')
