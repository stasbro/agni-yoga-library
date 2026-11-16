import sys, tempfile, unittest, re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from account_backend import AccountService, AccountError
class AccountsTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.now=1000;self.messages=[];self.service=AccountService(self.temp.name,self.messages.append,lambda:self.now)
 def tearDown(self):self.temp.cleanup()
 def request(self,email='reader@example.test',name='Читатель'):
  result=self.service.request_code({'email':email,'name':name,'mode':'register'},'127.0.0.1');code=re.search(r'\d{5}',self.messages[-1].get_body(preferencelist=('plain',)).get_content()).group();return result['challenge'],code
 def login(self,email='reader@example.test'):
  challenge,code=self.request(email);result,token=self.service.verify({'challenge':challenge,'code':code},{});return result,{'Cookie':'ay_session='+token,'X-CSRF-Token':result['csrf']}
 def test_unknown_login_and_multipart_mail(self):
  with self.assertRaises(AccountError) as error:self.service.request_code({'email':'absent@example.test','mode':'login'},'127.0.0.1')
  self.assertEqual(error.exception.status,404);self.assertEqual(len(self.messages),0)
  self.request();message=self.messages[-1];self.assertIn('Центр авторизации',message.get_body(preferencelist=('plain',)).get_content());self.assertIn('font-size:56px',message.get_body(preferencelist=('html',)).get_content())
 def test_verified_identity_session_and_replay(self):
  challenge,code=self.request();self.assertNotIn(code,challenge);result,token=self.service.verify({'challenge':challenge,'code':code},{})
  self.assertEqual(result['user']['email'],'reader@example.test');self.assertIsNotNone(self.service.session({'Cookie':'ay_session='+token}))
  with self.assertRaises(AccountError):self.service.verify({'challenge':challenge,'code':code},{})
 def test_attempt_limit_and_expiry(self):
  challenge,code=self.request();wrong='11111' if code!='11111' else '22222'
  for _ in range(5):
   with self.assertRaises(AccountError):self.service.verify({'challenge':challenge,'code':wrong},{})
  with self.assertRaises(AccountError) as caught:self.service.verify({'challenge':challenge,'code':code},{})
  self.assertEqual(caught.exception.status,429)
  self.now+=61;challenge,code=self.request();self.now+=601
  with self.assertRaises(AccountError):self.service.verify({'challenge':challenge,'code':code},{})
 def test_resend_and_csrf(self):
  result,headers=self.login()
  with self.assertRaises(AccountError) as caught:self.service.request_code({'email':'reader@example.test','name':'Тест'},'127.0.0.1')
  self.assertEqual(caught.exception.status,429)
  with self.assertRaises(AccountError):self.service.require({'Cookie':headers['Cookie']},True)
  self.assertEqual(self.service.require(headers,True)['id'],result['user']['id'])
 def test_state_isolation_conflicts_and_logout(self):
  a,ha=self.login('a@example.test');b,hb=self.login('b@example.test');ua=self.service.require(ha);ub=self.service.require(hb)
  state={'favorites':[{'url':'/a','hash':'#read/1/0','text':'Текст'}],'library':{'categories':[],'removedCategories':[],'items':{'/a':{'annotations':[{'id':'n','quote':'Текст','start':0,'end':5,'comment':'Заметка'}]}}}}
  self.assertEqual(self.service.save_state(ua,{'revision':0,'state':state})['revision'],1)
  self.assertEqual(self.service.state(ua)['state'],state);self.assertEqual(self.service.state(ub)['state']['favorites'],[])
  with self.assertRaises(AccountError) as conflict:self.service.save_state(ua,{'revision':0,'state':state})
  self.assertEqual(conflict.exception.status,409);self.assertEqual(conflict.exception.data['state'],state)
  state['favorites'][0]['hash']='javascript:alert(1)'
  with self.assertRaises(AccountError):self.service.save_state(ua,{'revision':1,'state':state})
  self.service.logout(ha);self.assertIsNone(self.service.session(ha));self.assertIsNotNone(self.service.session(hb))
 def test_profile_change(self):
  result,headers=self.login();updated=self.service.profile(self.service.require(headers),{'name':'Новое имя'});self.assertEqual(updated['user']['name'],'Новое имя');self.assertEqual(self.service.session(headers)['name'],'Новое имя')
 def test_name_not_replaced_before_verification(self):
  result,headers=self.login();self.now+=61;challenge,code=self.request(name='Другое имя');updated,token=self.service.verify({'challenge':challenge,'code':code},{})
  self.assertEqual(updated['user']['name'],'Читатель')
if __name__=='__main__':unittest.main()
