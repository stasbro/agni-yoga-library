import sys,unittest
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
