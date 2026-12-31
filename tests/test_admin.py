import csv
import http.client
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from account_backend import AccountService,AccountError
from admin_backend import AdminService
from serve import save_newsletter_email
import serve

class AdminTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.directory=Path(self.temp.name)
        self.accounts=AccountService(self.directory,lambda *args:None)
        self.admin=AdminService(self.accounts,self.directory)
        with self.accounts.db() as db:
            db.execute('INSERT INTO users VALUES (?,?,?,?)',('test-id','reader@example.test','Reader',1700000000))
            db.execute('INSERT INTO sessions VALUES (?,?,?,?)',('test-session','test-id','csrf',9999999999))
            db.execute('INSERT INTO states VALUES (?,?,?)',('test-id',2,'{"bookmarks":[]}'))
        save_newsletter_email('subscriber@example.test',self.directory/'newsletter.sqlite3','=FORMULA')
    def tearDown(self):self.temp.cleanup()
    def login(self):
        token=self.admin.authenticate('test-admin-password-123',True)
        headers={'Cookie':'ay_admin='+token};headers['X-CSRF-Token']=self.admin.require(headers)['csrf'];return headers
    def test_authentication_csrf_session_expiry_and_single_setup(self):
        self.assertFalse(self.admin.configured())
        with self.assertRaises(AccountError):self.admin.require({})
        headers=self.login();self.assertTrue(self.admin.configured())
        with self.assertRaises(AccountError):self.admin.require({'Cookie':headers['Cookie']},True)
        self.admin.require(headers,True)
        with self.assertRaises(AccountError):self.admin.authenticate('test-admin-password-123',True)
        with self.assertRaises(AccountError):self.admin.authenticate('wrong-password-123')
        self.admin.logout(headers)
        with self.assertRaises(AccountError):self.admin.require(headers)
    def test_edit_revokes_user_sessions_but_keeps_reading_state(self):
        self.admin.update({'entity':'users','id':'test-id','name':'Changed','email':'changed@example.test','originalEmail':'reader@example.test','originalName':'Reader'})
        with self.accounts.db() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM sessions').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT revision,payload FROM states').fetchone()[0],2)
        self.assertEqual(self.admin.rows('users')[0]['name'],'Changed')
        with self.assertRaises(AccountError):self.admin.update({'entity':'users','id':'test-id','name':'Old','email':'reader@example.test','originalEmail':'reader@example.test','originalName':'Reader'})
    def test_subscribers_export_and_users_stay_separate_and_formula_safe(self):
        rows=list(csv.reader(io.StringIO(self.admin.export('subscribers').decode('utf-8-sig')),delimiter=';'))
        self.assertEqual(len(rows),2);self.assertEqual(rows[1][0],'subscriber@example.test');self.assertEqual(rows[1][1],"'=FORMULA")
        self.admin.update({'entity':'subscribers','id':'subscriber@example.test','name':'Subscriber','email':'new@example.test','originalEmail':'subscriber@example.test','originalName':'=FORMULA'})
        self.assertEqual(self.admin.rows('subscribers')[0]['email'],'new@example.test')
        self.assertEqual(self.admin.rows('users')[0]['email'],'reader@example.test')
    def test_invalid_duplicate_and_unknown_records_cannot_overwrite(self):
        for data in ({'entity':'states'}, {'entity':'users','id':'test-id','name':'X','email':'invalid','originalEmail':'reader@example.test','originalName':'Reader'}):
            with self.assertRaises(AccountError):self.admin.update(data)
        with self.accounts.db() as db:db.execute('INSERT INTO users VALUES (?,?,?,?)',('second','second@example.test','Second',1700000000))
        with self.assertRaises(AccountError):self.admin.update({'entity':'users','id':'test-id','name':'Reader','email':'second@example.test','originalEmail':'reader@example.test','originalName':'Reader'})
        self.assertEqual(self.admin.rows('users')[1]['email'],'reader@example.test')
    def test_http_rejects_cross_origin_and_unauthenticated_exports(self):
        previous=serve.admin;serve.admin=self.admin
        class QuietHandler(serve.Handler):
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),QuietHandler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            conn=http.client.HTTPConnection('127.0.0.1',server.server_port)
            conn.request('GET','/api/admin/export?list=users');response=conn.getresponse();self.assertEqual(response.status,401);response.read()
            origin='http://127.0.0.1:'+str(server.server_port)
            conn.request('POST','/api/admin/setup',json.dumps({'password':'test-admin-password-123'}),{'Origin':'https://external.example','Content-Type':'application/json'})
            response=conn.getresponse();self.assertEqual(response.status,403);response.read();self.assertFalse(self.admin.configured())
            conn.request('POST','/api/admin/setup',json.dumps({'password':'test-admin-password-123'}),{'Origin':origin,'Content-Type':'application/json'})
            response=conn.getresponse();self.assertEqual(response.status,200);cookie=response.getheader('Set-Cookie');response.read()
            self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie)
            conn.request('GET','/api/admin/records',headers={'Cookie':cookie,'Sec-Fetch-Site':'cross-site'})
            response=conn.getresponse();self.assertEqual(response.status,403);response.read()
            conn.request('GET','/api/admin/export?list=users',headers={'Cookie':cookie})
            response=conn.getresponse();self.assertEqual(response.status,200);self.assertIn('attachment',response.getheader('Content-Disposition'));self.assertIn(b'reader@example.test',response.read());conn.close()
        finally:server.shutdown();server.server_close();thread.join();serve.admin=previous
