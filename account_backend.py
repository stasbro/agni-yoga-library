"""Local account API. Private SQLite storage is deliberately outside dist/."""
import hashlib, hmac, json, os, re, secrets, sqlite3, time
from email.message import EmailMessage
from pathlib import Path
from http.cookies import SimpleCookie

class AccountError(Exception):
 def __init__(self, status, message, **data): self.status=status; self.data={'error':message, **data}

class AccountService:
 def __init__(self, directory, send_mail, clock=time.time):
  self.directory=Path(directory); self.directory.mkdir(parents=True,exist_ok=True,mode=0o700)
  os.chmod(self.directory,0o700); self.db_path=self.directory/'accounts.sqlite3'; self.send_mail=send_mail; self.clock=clock
  key=self.directory/'account.key'
  try:
   fd=os.open(str(key),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'wb') as f:f.write(secrets.token_bytes(32))
  except FileExistsError:pass
  self.key=key.read_bytes()
  with self.db() as db:db.executescript('''
   CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT NOT NULL UNIQUE,name TEXT NOT NULL,created REAL NOT NULL);
   CREATE TABLE IF NOT EXISTS challenges(id TEXT PRIMARY KEY,email TEXT NOT NULL,name TEXT NOT NULL,digest TEXT NOT NULL,created REAL NOT NULL,expires REAL NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,used INTEGER NOT NULL DEFAULT 0,ip TEXT NOT NULL);
   CREATE INDEX IF NOT EXISTS challenge_email ON challenges(email,created);
   CREATE INDEX IF NOT EXISTS challenge_ip ON challenges(ip,created);
   CREATE TABLE IF NOT EXISTS auth_requests(ip TEXT NOT NULL,created REAL NOT NULL);
   CREATE INDEX IF NOT EXISTS auth_request_ip ON auth_requests(ip,created);
   CREATE TABLE IF NOT EXISTS sessions(digest TEXT PRIMARY KEY,user_id TEXT NOT NULL,csrf TEXT NOT NULL,expires REAL NOT NULL);
   CREATE TABLE IF NOT EXISTS states(user_id TEXT PRIMARY KEY,revision INTEGER NOT NULL DEFAULT 0,payload TEXT NOT NULL);
  ''')
  os.chmod(self.db_path,0o600)
 def db(self):
  db=sqlite3.connect(str(self.db_path),timeout=15);db.row_factory=sqlite3.Row;return db
 def digest(self,value):return hmac.new(self.key,value.encode(),hashlib.sha256).hexdigest()
 def cookie_token(self,headers):
  c=SimpleCookie()
  try:c.load(headers.get('Cookie',''));return c['ay_session'].value if 'ay_session' in c else ''
  except:return ''
 def session(self,headers):
  token=self.cookie_token(headers)
  with self.db() as db:row=db.execute('SELECT s.csrf,s.expires,u.id,u.email,u.name FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.digest=? AND s.expires>?',(self.digest(token),self.clock())).fetchone()
  return dict(row) if row else None
 def require(self,headers,write=False):
  user=self.session(headers)
  if not user:raise AccountError(401,'Войдите в профиль')
  if headers.get('X-Account-Id') and headers.get('X-Account-Id')!=user['id']:raise AccountError(409,'Профиль изменился. Войдите снова')
  if write and not hmac.compare_digest(user['csrf'],headers.get('X-CSRF-Token','')):raise AccountError(403,'Обновите страницу и повторите попытку')
  return user
 def record_auth_request(self,ip,now):
  # Count failed lookups and mail failures too; a challenge is not a request counter.
  with self.db() as db:
   db.execute('BEGIN IMMEDIATE')
   db.execute('DELETE FROM auth_requests WHERE created<=?',(now-3600,))
   db.execute('DELETE FROM challenges WHERE created<?',(now-86400,))
   db.execute('DELETE FROM sessions WHERE expires<=?',(now,))
   key=self.digest(ip)
   if db.execute('SELECT count(*) FROM auth_requests WHERE ip=?',(key,)).fetchone()[0]>=15 or db.execute('SELECT count(*) FROM auth_requests').fetchone()[0]>=180:
    raise AccountError(429,'Слишком много запросов. Попробуйте позже')
   db.execute('INSERT INTO auth_requests VALUES(?,?)',(key,now))
 def request_code(self,data,ip):
  email=str(data.get('email','')).strip().casefold();name=str(data.get('name','')).strip();now=self.clock()
  if len(email)>254 or not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',email):raise AccountError(400,'Укажите корректный адрес электронной почты',field='email')
  if not name and data.get('mode')=='register':raise AccountError(400,'Укажите имя',field='name')
  if len(name)>60 or any(ord(c)<32 for c in name):raise AccountError(400,'Имя должно содержать от 1 до 60 символов',field='name')
  if data.get('mode','register') not in ('login','register'):raise AccountError(400,'Некорректный способ входа')
  self.record_auth_request(ip,now)
  challenge=secrets.token_urlsafe(24);code=str(secrets.randbelow(90000)+10000)
  with self.db() as db:
   db.execute('BEGIN IMMEDIATE')
   if data.get('mode')=='login' and not db.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone():raise AccountError(404,'Такой адрес не найден или проверьте правильность ввода электронной почты',field='email')
   if db.execute('SELECT count(*) FROM challenges WHERE ip=? AND created>?',(ip,now-3600)).fetchone()[0]>=15:raise AccountError(429,'Слишком много запросов. Попробуйте через час')
   if db.execute('SELECT count(*) FROM challenges WHERE email=? AND created>?',(email,now-3600)).fetchone()[0]>=6:raise AccountError(429,'Слишком много писем. Попробуйте через час')
   last=db.execute('SELECT created FROM challenges WHERE email=? ORDER BY created DESC LIMIT 1',(email,)).fetchone()
   if last and now-last['created']<60:raise AccountError(429,'Новый код можно запросить через минуту',retryAfter=max(1,int(60-now+last['created'])))
   db.execute('INSERT INTO challenges(id,email,name,digest,created,expires,ip) VALUES(?,?,?,?,?,?,?)',(challenge,email,name,self.digest(challenge+':'+code),now,now+600,ip))
  message=EmailMessage();message['Subject']='Код входа в библиотеку';message['From']=os.environ.get('AY_MAIL_FROM','Библиотека <noreply@dalekozashli.ru>');message['To']=email
  message.set_content(f'Библиотека Агни Йоги\nЦентр авторизации\n\nВаш код: {code}\nДействует 10 минут. Никому не сообщайте его. Если вы не запрашивали вход, просто проигнорируйте письмо.\n\nБиблиотека Агни-Йоги\nhttps://dalekozashli.ru/ay/')
  message.add_alternative(f'<html lang="ru"><body style="margin:0;background:#faf9f5;color:#3d3d3a;font-family:Arial,sans-serif"><div style="max-width:520px;margin:32px auto;padding:32px"><h1 style="font-size:24px;font-weight:400;color:#df7957">Библиотека Агни Йоги</h1><p>Центр авторизации</p><p style="margin-top:36px">Ваш код:</p><div style="font-size:56px;font-weight:700;letter-spacing:8px;line-height:1.3">{code}</div><p style="line-height:1.6">Действует 10 минут. Никому не сообщайте его. Если вы не запрашивали вход, просто проигнорируйте письмо.</p><p style="margin-top:36px">Библиотека Агни-Йоги<br><a href="https://dalekozashli.ru/ay/" style="color:#df7957">https://dalekozashli.ru/ay/</a></p></div></body></html>',subtype='html')
  try:self.send_mail(message)
  except Exception:
   with self.db() as db:db.execute('DELETE FROM challenges WHERE id=?',(challenge,))
   raise AccountError(503,'Не удалось отправить письмо. Попробуйте позже')
  return {'challenge':challenge,'expiresIn':600,'retryAfter':60}
 def verify(self,data,headers):
  challenge=str(data.get('challenge',''));code=str(data.get('code',''));now=self.clock();error=None
  with self.db() as db:
   db.execute('BEGIN IMMEDIATE');row=db.execute('SELECT * FROM challenges WHERE id=?',(challenge,)).fetchone()
   if not row or row['used'] or row['expires']<=now:raise AccountError(400,'Код истёк. Запросите новый')
   if row['attempts']>=5:raise AccountError(429,'Попытки закончились. Запросите новый код')
   db.execute('UPDATE challenges SET attempts=attempts+1 WHERE id=?',(challenge,))
   if not re.fullmatch(r'\d{5}',code) or not hmac.compare_digest(row['digest'],self.digest(challenge+':'+code)):error=AccountError(400,'Неверный код',attemptsLeft=max(0,4-row['attempts']))
   else:
    user=db.execute('SELECT id,email,name FROM users WHERE email=?',(row['email'],)).fetchone()
    if not user:
     if not row['name']:error=AccountError(400,'Для первого входа укажите имя во вкладке «Регистрация»')
     else:
      user={'id':secrets.token_urlsafe(18),'email':row['email'],'name':row['name']};db.execute('INSERT INTO users VALUES(?,?,?,?)',(user['id'],user['email'],user['name'],now))
    if not error:
     db.execute('UPDATE challenges SET used=1 WHERE id=? OR email=?',(challenge,row['email']))
     db.execute('DELETE FROM sessions WHERE digest=? OR expires<=?',(self.digest(self.cookie_token(headers)),now))
     token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(24);db.execute('INSERT INTO sessions VALUES(?,?,?,?)',(self.digest(token),user['id'],csrf,now+30*86400))
  if error:raise error
  return {'user':dict(user),'csrf':csrf},token
 def state(self,user):
  with self.db() as db:row=db.execute('SELECT revision,payload FROM states WHERE user_id=?',(user['id'],)).fetchone()
  return {'revision':row['revision'],'state':json.loads(row['payload'])} if row else {'revision':0,'state':{'favorites':[],'library':{'categories':[],'removedCategories':[],'items':{}}}}
 def save_state(self,user,data):
  state=data.get('state');self.validate_state(state);payload=json.dumps(state,ensure_ascii=False)
  if len(payload.encode())>5*1024*1024:raise AccountError(413,'Избранное слишком велико для синхронизации')
  with self.db() as db:
   db.execute('BEGIN IMMEDIATE');row=db.execute('SELECT revision,payload FROM states WHERE user_id=?',(user['id'],)).fetchone();revision=row['revision'] if row else 0
   if data.get('revision')!=revision:raise AccountError(409,'Избранное обновилось на другом устройстве',revision=revision,state=json.loads(row['payload']) if row else self.state(user)['state'])
   revision+=1;db.execute('INSERT OR REPLACE INTO states VALUES(?,?,?)',(user['id'],revision,payload))
  return {'revision':revision}
 def validate_state(self,state):
  def fail(message):raise AccountError(400,message)
  def safe_key(value):return isinstance(value,str) and 0<len(value)<=2000 and value not in ('__proto__','prototype','constructor') and not any(ord(c)<32 for c in value)
  if not isinstance(state,dict) or not isinstance(state.get('favorites'),list) or len(state['favorites'])>5000:fail('Некорректный формат избранного')
  for item in state['favorites']:
   if not isinstance(item,dict) or not safe_key(item.get('url')) or not isinstance(item.get('text'),str) or len(item['text'])>500000:fail('Некорректная карточка')
   if not isinstance(item.get('hash'),str) or not re.fullmatch(r'(?:\#(?:read|worlds|worlds-page|notebook)/[0-9]+(?:/[0-9]+){0,2}|\#collection/[0-9]+/post%3D[0-9]+)',item['hash']):fail('Некорректная ссылка карточки')
   for key in ('book','title','date','coordinate','roman','navLabel','displayTitle'):
    if key in item and item[key] is not None and (not isinstance(item[key],str) or len(item[key].encode())>10000):fail('Некорректный заголовок карточки')
   if item.get('number') is not None and (type(item['number']) not in (str,int) or len(str(item['number']))>100):fail('Некорректный номер параграфа')
   for key in ('formattedHTML','html'):
    if key in item and (not isinstance(item[key],str) or len(item[key].encode())>1500000):fail('Некорректное оформление карточки')
  lib=state.get('library')
  if not isinstance(lib,dict) or not isinstance(lib.get('categories'),list) or not isinstance(lib.get('items'),dict) or not isinstance(lib.get('removedCategories',[]),list):fail('Некорректный формат папок')
  if len(lib['categories'])>500 or len(lib.get('removedCategories',[]))>500 or len(lib['items'])>10000:fail('Слишком много записей')
  for category in lib['categories']+lib.get('removedCategories',[]):
   if not isinstance(category,dict) or not safe_key(category.get('id')) or not isinstance(category.get('name'),str) or not 1<=len(category['name'])<=100:fail('Некорректная папка')
  for key,item in lib['items'].items():
   if not safe_key(key) or not isinstance(item,dict) or not isinstance(item.get('category',''),str) or len(item.get('category',''))>2000 or not isinstance(item.get('annotations',[]),list) or len(item.get('annotations',[]))>1000:fail('Некорректные пометки')
   for note in item.get('annotations',[]):
    if not isinstance(note,dict) or not safe_key(note.get('id')) or not isinstance(note.get('quote'),str) or len(note['quote'])>500000 or type(note.get('start')) is not int or type(note.get('end')) is not int or not 0<=note['start']<note['end']<=10000000 or not isinstance(note.get('comment',''),str) or len(note.get('comment',''))>10000:fail('Некорректный комментарий')
 def logout(self,headers):
  with self.db() as db:db.execute('DELETE FROM sessions WHERE digest=?',(self.digest(self.cookie_token(headers)),))
 def profile(self,user,data):
  name=str(data.get('name','')).strip()
  if not 1<=len(name)<=60 or any(ord(c)<32 for c in name):raise AccountError(400,'Укажите имя длиной до 60 символов')
  with self.db() as db:db.execute('UPDATE users SET name=? WHERE id=?',(name,user['id']))
  return {'user':{'id':user['id'],'email':user['email'],'name':name}}
