"""Local-only administration. Passwords, sessions and account state never leave storage."""
import csv
import hashlib
import hmac
import io
import secrets
import sqlite3
import time
from collections import deque
from contextlib import closing
from http.cookies import SimpleCookie, CookieError
from pathlib import Path
from threading import Lock
from account_backend import AccountError


class AdminService:
    def __init__(self, accounts, directory, clock=time.time):
        self.accounts=accounts
        self.directory=Path(directory)
        self.path=self.directory/'admin.sqlite3'
        self.newsletter=self.directory/'newsletter.sqlite3'
        self.clock=clock
        self.sessions={}
        self.attempts=deque()
        self.lock=Lock()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS administrator (id INTEGER PRIMARY KEY CHECK(id=1), salt BLOB NOT NULL, digest BLOB NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS audit (changed_at REAL NOT NULL, entity TEXT NOT NULL, record_id TEXT NOT NULL)')
        self.path.chmod(0o600)

    def configured(self):
        with closing(sqlite3.connect(self.path)) as db:
            return bool(db.execute('SELECT 1 FROM administrator WHERE id=1').fetchone())

    def authenticate(self, password, setup=False):
        if not isinstance(password,str) or not 12<=len(password)<=256:
            raise AccountError(400,'Пароль должен содержать от 12 до 256 символов.')
        with self.lock:
            now=self.clock()
            while self.attempts and self.attempts[0]<now-900:self.attempts.popleft()
            if len(self.attempts)>=10:raise AccountError(429,'Слишком много попыток. Повторите через 15 минут.')
            self.attempts.append(now)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute('BEGIN IMMEDIATE')
                row=db.execute('SELECT salt,digest FROM administrator WHERE id=1').fetchone()
                if setup:
                    if row:raise AccountError(409,'Администратор уже настроен. Войдите с паролем.')
                    salt=secrets.token_bytes(16)
                    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)
                    db.execute('INSERT INTO administrator VALUES (1,?,?)',(salt,digest))
                elif not row or not hmac.compare_digest(row[1],hashlib.pbkdf2_hmac('sha256',password.encode(),row[0],600000)):
                    raise AccountError(401,'Неверный пароль.')
            self.sessions={key:value for key,value in self.sessions.items() if value['expires']>now}
            token=secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(token.encode()).hexdigest()]={'csrf':secrets.token_urlsafe(32),'expires':now+28800}
            return token

    def session_key(self, headers):
        cookie=SimpleCookie()
        try:cookie.load(headers.get('Cookie',''));token=cookie['ay_admin'].value
        except (CookieError,KeyError,ValueError):token=''
        return hashlib.sha256(token.encode()).hexdigest()

    def require(self, headers, write=False):
        with self.lock:
            session=self.sessions.get(self.session_key(headers))
            if not session or session['expires']<=self.clock():raise AccountError(401,'Войдите в административную панель.')
            if write and not hmac.compare_digest(session['csrf'],headers.get('X-CSRF-Token','')):
                raise AccountError(403,'Обновите страницу и повторите попытку.')
            return session.copy()

    def logout(self,headers):
        with self.lock:self.sessions.pop(self.session_key(headers),None)

    def rows(self,entity):
        if entity=='users':
            with self.accounts.db() as db:
                return [dict(row) for row in db.execute('SELECT id,email,name,created FROM users ORDER BY created DESC,id')]
        if entity!='subscribers':raise AccountError(400,'Неизвестный список.')
        if not self.newsletter.exists():return []
        with closing(sqlite3.connect(self.newsletter)) as db:
            db.row_factory=sqlite3.Row
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='subscribers'").fetchone():return []
            has_name='name' in {row[1] for row in db.execute('PRAGMA table_info(subscribers)')}
            return [dict(row) for row in db.execute("SELECT email AS id,email,"+('name' if has_name else "'' AS name")+",created_at AS created FROM subscribers ORDER BY created_at DESC,email")]

    def update(self, data):
        entity=data.get('entity')
        if entity not in ('users','subscribers'):raise AccountError(400,'Неизвестный список.')
        record_id=data.get('id')
        name=data.get('name');email=data.get('email')
        if not isinstance(record_id,str) or not isinstance(name,str) or not isinstance(email,str):raise AccountError(400,'Некорректные данные.')
        name=name.strip();email=email.strip().lower()
        from newsletter_validation import validate_subscriber
        try:validate_subscriber(email,name)
        except ValueError as error:raise AccountError(400,str(error))
        if entity=='users' and not 1<=len(name)<=60:raise AccountError(400,'Укажите имя длиной до 60 символов.')
        try:
            if entity=='users':
                with self.accounts.db() as db:
                    db.execute('BEGIN IMMEDIATE')
                    row=db.execute('SELECT email,name FROM users WHERE id=?',(record_id,)).fetchone()
                    self.check_original(row,data)
                    db.execute('UPDATE users SET name=?,email=? WHERE id=?',(name,email,record_id))
                    if email!=row['email']:
                        db.execute('DELETE FROM sessions WHERE user_id=?',(record_id,))
                        db.execute('DELETE FROM challenges WHERE email IN (?,?)',(row['email'],email))
            else:
                with closing(sqlite3.connect(self.newsletter)) as db, db:
                    db.execute('BEGIN IMMEDIATE')
                    db.row_factory=sqlite3.Row
                    if 'name' not in {r[1] for r in db.execute('PRAGMA table_info(subscribers)')}:
                        db.execute("ALTER TABLE subscribers ADD COLUMN name TEXT NOT NULL DEFAULT ''")
                    row=db.execute('SELECT email,name FROM subscribers WHERE email=?',(record_id,)).fetchone()
                    self.check_original(row,data)
                    db.execute('UPDATE subscribers SET name=?,email=? WHERE email=?',(name,email,record_id))
        except sqlite3.IntegrityError:raise AccountError(409,'Этот адрес уже есть в списке.')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT INTO audit VALUES (?,?,?)',(self.clock(),entity,record_id))
        return {'ok':True}

    @staticmethod
    def check_original(row,data):
        if not row:raise AccountError(404,'Запись не найдена.')
        if row['email']!=data.get('originalEmail') or row['name']!=data.get('originalName'):
            raise AccountError(409,'Запись уже изменена. Обновите список.')

    def export(self, entity):
        output=io.StringIO(newline='');writer=csv.writer(output,delimiter=';')
        writer.writerow(['Email','Имя','Дата регистрации' if entity=='users' else 'Дата подписки'])
        for row in self.rows(entity):
            date=row['created']
            if isinstance(date,(float,int)):date=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime(date))
            cells=[row['email'],row['name'],str(date)]
            writer.writerow(["'"+cell if cell.lstrip().startswith(('=','+','-','@','\t','\r','\n')) else cell for cell in cells])
        return ('\ufeff'+output.getvalue()).encode('utf-8')
