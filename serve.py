from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse,parse_qs,unquote
import urllib.request,re,html,json,os
from pathlib import Path
from contextlib import closing
import sqlite3
from account_backend import AccountService, AccountError
from local_mail import InboxServer, send_mail, inbox_messages
ROOT=Path(__file__).resolve().parent
LOCAL_MAIL=not bool(os.environ.get("AY_SMTP_HOST"))
PRIVATE=ROOT/"private"
accounts=None
admin=None
from search_backend import search
from local_backups import Backups
DIST=ROOT/"dist"

def save_newsletter_email(email, storage, name=''):
 email=email.strip()
 name=name.strip()
 from newsletter_validation import validate_subscriber
 validate_subscriber(email,name)
 with closing(sqlite3.connect(storage)) as db, db:
  db.execute('CREATE TABLE IF NOT EXISTS subscribers (email TEXT PRIMARY KEY, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
  if 'name' not in {row[1] for row in db.execute('PRAGMA table_info(subscribers)')}:
   db.execute("ALTER TABLE subscribers ADD COLUMN name TEXT NOT NULL DEFAULT ''")
  db.execute('INSERT INTO subscribers(email,name) VALUES (?,?) ON CONFLICT(email) DO UPDATE SET name=CASE WHEN excluded.name<>\'\' THEN excluded.name ELSE subscribers.name END',(email.lower(),name))

class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,directory=str(DIST),**kwargs)
 def end_headers(self):
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('Referrer-Policy','same-origin')
  self.send_header('X-Frame-Options','DENY')
  self.send_header('Content-Security-Policy',"object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
  super().end_headers()
 def local_request(self):
  port=str(self.server.server_port)
  return self.headers.get('Host') in ('localhost:'+port,'127.0.0.1:'+port)
 def static_allowed(self):
  file=Path(self.translate_path(self.path)).resolve()
  try:relative=file.relative_to(DIST.resolve())
  except ValueError:return False
  if any(part.startswith('.') for part in relative.parts):return False
  return file.suffix.lower() not in {'.php','.py','.zip','.gz','.tar','.sql','.sqlite','.sqlite3','.db','.key','.pem','.log','.aybak','.bak'}
 def do_HEAD(self):
  if not self.local_request() or not self.static_allowed():return self.send_error(403)
  super().do_HEAD()

 def account_json(self,data,status=200,cookie=None):
  payload=json.dumps(data,ensure_ascii=False).encode();self.send_response(status)
  self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
  if cookie:self.send_header('Set-Cookie',cookie)
  self.end_headers();self.wfile.write(payload)
 def account_request(self,write=False):
  try:
   if self.headers.get('Host') not in ('localhost:8765','127.0.0.1:8765'):raise AccountError(403,'Недопустимый адрес сервера')
   data={}
   if write:
    if self.headers.get('Origin') not in ('http://localhost:8765','http://127.0.0.1:8765'):raise AccountError(403,'Недопустимый источник запроса')
    if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise AccountError(415,'Требуется JSON')
    size=int(self.headers.get('Content-Length','0'))
    if size<0 or size>5*1024*1024:raise AccountError(413,'Слишком большой запрос')
    data=json.loads(self.rfile.read(size) or '{}')
    if not isinstance(data,dict):raise AccountError(400,'Некорректный запрос')
   path=urlparse(self.path).path
   if path=='/api/account/session' and not write:
    user=accounts.session(self.headers);return self.account_json({'user':{k:user[k] for k in ('id','email','name')} if user else None,'csrf':user['csrf'] if user else None,'mailMode':'local' if LOCAL_MAIL else 'smtp'})
   if path=='/api/account/request' and write:return self.account_json(accounts.request_code(data,self.client_address[0]))
   if path=='/api/account/verify' and write:
    result,token=accounts.verify(data,self.headers);return self.account_json(result,cookie='ay_session='+token+'; HttpOnly; SameSite=Lax; Path=/; Max-Age=2592000')
   user=accounts.require(self.headers,write)
   if path=='/api/account/state':return self.account_json(accounts.save_state(user,data) if write else accounts.state(user))
   if path=='/api/account/profile' and write:return self.account_json(accounts.profile(user,data))
   if path=='/api/account/logout' and write:
    accounts.logout(self.headers);return self.account_json({'ok':True},cookie='ay_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0')
   raise AccountError(404,'Страница не найдена')
  except AccountError as error:self.account_json(error.data,error.status)
  except (ValueError,TypeError):self.account_json({'error':'Некорректный запрос'},400)
  except Exception:self.account_json({'error':'Сервис временно недоступен'},500)
 def do_POST(self):
  if self.path.startswith('/api/admin/'):return self.admin_request(True)
  if self.path in ('/api/newsletter','/api/newsletter.php'):return self.newsletter_request()
  if self.path.startswith('/api/account/'):return self.account_request(True)
  self.send_error(404)

 def admin_request(self,write=False):
  try:
   if not self.local_request() or self.client_address[0]!='127.0.0.1':raise AccountError(403,'Только локальный доступ.')
   origin='http://'+self.headers.get('Host','')
   if self.headers.get('Sec-Fetch-Site') not in (None,'none','same-origin') or self.headers.get('Origin',origin)!=origin:raise AccountError(403,'Недопустимый источник запроса.')
   data={}
   if write:
    if self.headers.get('Origin')!=origin:raise AccountError(403,'Недопустимый источник запроса.')
    if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise AccountError(415,'Требуется JSON.')
    size=int(self.headers.get('Content-Length','0'))
    if not 0<size<=4096:raise AccountError(413,'Некорректный размер запроса.')
    data=json.loads(self.rfile.read(size))
    if not isinstance(data,dict):raise AccountError(400,'Некорректный запрос.')
   path=urlparse(self.path).path
   if path=='/api/admin/session' and not write:
    try:session=admin.require(self.headers)
    except AccountError:session=None
    return self.account_json({'authenticated':bool(session),'csrf':session['csrf'] if session else None,'needsSetup':not admin.configured()})
   if path in ('/api/admin/login','/api/admin/setup') and write:
    token=admin.authenticate(data.get('password'),path.endswith('/setup'))
    return self.account_json({'ok':True},cookie='ay_admin='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800')
   admin.require(self.headers,write)
   if path=='/api/admin/logout' and write:
    admin.logout(self.headers);return self.account_json({'ok':True},cookie='ay_admin=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
   if path=='/api/admin/records' and not write:
    return self.account_json({'users':admin.rows('users'),'subscribers':admin.rows('subscribers')})
   if path=='/api/admin/update' and write:return self.account_json(admin.update(data))
   if path=='/api/admin/export' and not write:
    entity=parse_qs(urlparse(self.path).query).get('list',['subscribers'])[0]
    if entity not in ('users','subscribers'):raise AccountError(400,'Неизвестный список.')
    payload=admin.export(entity)
    self.send_response(200);self.send_header('Content-Type','text/csv; charset=utf-8');self.send_header('Content-Disposition','attachment; filename="'+entity+'.csv"');self.send_header('X-Robots-Tag','noindex, nofollow');self.end_headers();self.wfile.write(payload);return
   raise AccountError(404,'Страница не найдена.')
  except AccountError as error:self.account_json(error.data,error.status)
  except (ValueError,TypeError):self.account_json({'error':'Некорректные данные.'},400)
  except Exception:self.account_json({'error':'Не удалось выполнить действие. Повторите попытку.'},500)

 def newsletter_request(self):
  if not self.local_request() or self.headers.get('Origin')!='http://'+self.headers.get('Host',''):
   return self.account_json({'error':'Недопустимый источник запроса.'},403)
  if self.headers.get('Content-Type','').split(';')[0]!='application/x-www-form-urlencoded':
   return self.account_json({'error':'Некорректная форма.'},415)
  try:
   size=int(self.headers.get('Content-Length','0'))
   if not 0<size<=2048:
    return self.account_json({'error':'Некорректный размер запроса.'},413)
   data=parse_qs(self.rfile.read(size).decode('utf-8'),strict_parsing=True,max_num_fields=2)
   save_newsletter_email(data.get('email',[''])[0],PRIVATE/'newsletter.sqlite3',data.get('name',[''])[0])
  except ValueError:
   return self.account_json({'error':'Введите корректный электронный адрес.'},400)
  except sqlite3.Error:
   return self.account_json({'error':'Не удалось сохранить адрес. Попробуйте ещё раз.'},500)
  return self.account_json({'ok':True})

 def list_directory(self,path):
  self.send_error(403)
  return None
 def send_error(self,code,message=None,explain=None):
  if code in (403,404):
   with open(DIST/(str(int(code))+'.html'),'rb') as f:data=f.read().replace(b'/ay/',b'/')
   self.send_response(code);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(data)
  else:super().send_error(code,message,explain)

 def do_GET(self):
  if not self.local_request():return self.send_error(403)
  if self.path.startswith('/api/admin/'):return self.admin_request()
  if urlparse(self.path).path in ('/admin/','/admin'):
   if self.headers.get('Sec-Fetch-Site') not in (None,'none','same-origin'):return self.send_error(403)
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('X-Robots-Tag','noindex, nofollow');self.end_headers();self.wfile.write((DIST/'admin.html').read_bytes());return
  if self.path.startswith('/api/account/'):return self.account_request()
  if self.path=='/__mail/' and LOCAL_MAIL:
   if self.headers.get('Host') not in ('localhost:8765','127.0.0.1:8765'):return self.send_error(403)
   rows=inbox_messages(PRIVATE/'mail')
   content='<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Локальная почта</title><style>body{font:16px/1.5 system-ui;background:#faf9f5;color:#3d3d3a;max-width:740px;margin:40px auto;padding:0 20px}article{background:#f0eee6;padding:20px;border-radius:16px;margin:20px 0}pre{white-space:pre-wrap}</style><h1>Локальная почта</h1><p>Тестовый SMTP-сервер. Эти письма не отправлены в интернет.</p><a href="/__mail/">Обновить</a>'
   for row in rows:content+='<article><h2>'+html.escape(row['subject'])+'</h2><p>Кому: '+html.escape(row['to'])+'</p><pre>'+html.escape(row['text'])+'</pre></article>'
   if not rows:content+='<p>Писем пока нет.</p>'
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(content.encode());return
  if self.path.startswith('/api/search?'):
   try:
    params=parse_qs(urlparse(self.path).query);data=json.dumps(search(params.get('q',[''])[0],int(params.get('page',['1'])[0]),params.get('scope',['all'])[0]),ensure_ascii=False).encode()
    self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.end_headers();self.wfile.write(data)
   except Exception:self.send_error(502,'Search unavailable')
  elif self.path.startswith(('/api/text?', '/api/text.php?')):
   try:
    path=parse_qs(urlparse(self.path).query)['url'][0]
    if not path.startswith('/') or path.startswith('//') or ':' in path: raise ValueError()
    allowed=any(row.get('url')==path and not row.get('text') for file in (DIST/'data').glob('*.json') if file.stem.isdigit() for row in json.loads(file.read_text()))
    if not allowed:raise ValueError('Unknown source')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
     def redirect_request(self,*args,**kwargs):return None
    s=urllib.request.build_opener(NoRedirect).open('https://agniyoga.io'+path,timeout=30).read().decode()
    a=re.search(r'<article[^>]*>(.*?)</article>',s,re.S).group(1)
    a=re.sub(r'<(?:script|style)[^>]*>.*?</(?:script|style)>','',a,flags=re.S)
    a=re.sub(r'<(?:nav|header)[^>]*>.*?</(?:nav|header)>','',a,flags=re.S)
    a=re.sub(r'<br\s*/?>|</p>|</h\d>|</div>','\n',a)
    text=html.unescape(re.sub('<[^>]*>','',a)); text=re.sub(r'\n[ \t]*\n+','\n\n',text).strip()
    data=json.dumps({'text':text},ensure_ascii=False).encode();self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.end_headers();self.wfile.write(data)
   except Exception:self.send_error(502)
  else:
   if not self.static_allowed():return self.send_error(403)
   super().do_GET()
def main():
 global accounts,admin
 accounts=AccountService(PRIVATE,send_mail)
 from admin_backend import AdminService
 admin=AdminService(accounts,PRIVATE)
 Backups(PRIVATE,ROOT/"private-backups").start()
 if LOCAL_MAIL:
  mail=InboxServer(PRIVATE/'mail');mail.start()
  print('Local SMTP: 127.0.0.1:1025; inbox: http://localhost:8765/__mail/',flush=True)
 print('http://localhost:8765',flush=True)
 ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()

if __name__=='__main__':
 main()
