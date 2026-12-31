import sys,unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import search_backend as backend
class SearchScopeTest(unittest.TestCase):
 def setUp(self):backend.find_all.cache_clear()
 def tearDown(self):backend.find_all.cache_clear()
 def test_scope_and_text_only(self):
  rows=[{'title':'1','number':1,'text':'Йога и сердце'},{'title':'Йога','number':2,'text':'Только сердце'}]
  fixture=[({'id':70,'title':'Агни Йога. 1929'},rows),({'id':42,'title':'Грани Агни Йоги 1951'},rows),({'id':64,'title':'Основы буддизма','group':'additional'},rows),({'id':'urusvati','title':'Тетради Урусвати'},rows)]
  with patch.object(backend,'books',return_value=fixture):
   self.assertEqual(backend.search('йога',1,'all')['total'],4)
   teaching=backend.search('йога',1,'teaching');self.assertEqual(teaching['total'],1);self.assertEqual(teaching['results'][0]['book'],'Агни Йога. 1929')
   self.assertEqual(backend.search('йога',1,'grani')['total'],1)
   self.assertEqual(backend.search('йога',1,'invalid')['total'],4)
 def test_pagination_keeps_filter(self):
  rows=[{'title':str(i),'number':i,'text':'Сердце мира'} for i in range(1,24)]
  with patch.object(backend,'books',return_value=[({'id':42,'title':'Грани 1951'},rows)]):
   result=backend.search('сердце',2,'grani');self.assertEqual(result['pages'],3);self.assertEqual(result['page'],2);self.assertEqual(result['results'][0]['number'],11)
 def test_notebooks_scope_includes_archives_and_selections_only(self):
  rows=[{'title':'1','number':1,'text':'Сердце мира'}]
  fixture=[({'id':70,'title':'Агни Йога. 1929'},rows),
           ({'id':90,'title':'Тетрадь № 304','kind':'archive-notebook','group':'archive'},rows),
           ({'id':'urusvati','title':'Тетради Урусвати. Подборки'},rows)]
  with patch.object(backend,'books',return_value=fixture):
   result=backend.search('сердце',1,'notebooks')
   self.assertEqual(result['total'],2)
   self.assertEqual({row['book'] for row in result['results']},{fixture[1][0]['title'],fixture[2][0]['title']})

class SearchRefreshTest(unittest.TestCase):
 def test_updated_corpus_invalidates_cached_results(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'data').mkdir();catalog=[{'id':70,'title':'Агни Йога. 1929'}];(root/'catalog.json').write_text(json.dumps(catalog))
   path=root/'data/70.json';rows=[{'title':'1','number':1,'text':'Сердце мира'}];path.write_text(json.dumps(rows))
   backend.books.cache_clear();backend.find_all.cache_clear()
   with patch.object(backend,'ROOT',root):
    self.assertEqual(backend.search('сердце',1)['total'],1)
    rows.append({'title':'2','number':2,'text':'Сердце человека'});path.write_text(json.dumps(rows))
    self.assertEqual(backend.search('сердце',1)['total'],2)
   backend.books.cache_clear();backend.find_all.cache_clear()
