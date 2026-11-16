import unittest,tempfile,json,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from account_backend import AccountService
from local_backups import Backups
class BackupsTest(unittest.TestCase):
 def test_encrypted_verified_restore_and_tamper(self):
  with tempfile.TemporaryDirectory() as root:
   root=Path(root);service=AccountService(root/'private',lambda m:None)
   with service.db() as db:db.execute('INSERT INTO users VALUES(?,?,?,?)',('u','private@example.test','Имя',1));db.execute('INSERT INTO states VALUES(?,?,?)',('u',3,json.dumps({'favorites':[{'text':'Личная заметка'}]})))
   backups=Backups(root/'private',root/'backups');file=backups.create();self.assertNotIn('private@example.test',file.read_text());self.assertEqual(backups.verify(file),1);backups.restore(file,root/'restored')
   with sqlite3.connect(root/'restored/accounts.sqlite3') as db:self.assertEqual(db.execute('SELECT revision FROM states').fetchone()[0],3)
   self.assertEqual((root/'private/account.key').read_bytes(),(root/'restored/account.key').read_bytes())
   with self.assertRaises(ValueError):backups.restore(file,root/'private')
   payload=json.loads(file.read_text());payload['mac']='0'*64;file.write_text(json.dumps(payload))
   with self.assertRaises(ValueError):backups.verify(file)
