"""Encrypted daily SQLite snapshots; verified restore, never written under dist/."""
import base64,hashlib,hmac,json,os,secrets,sqlite3,subprocess,tempfile,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class Backups:
 def __init__(self,private,destination):
  self.private=Path(private);self.destination=Path(destination);self.destination.mkdir(parents=True,exist_ok=True,mode=0o700);os.chmod(self.destination,0o700);self.keyfile=self.destination/'.backup-key'
  try:
   fd=os.open(self.keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'w') as f:json.dump({'password':secrets.token_hex(32),'mac':secrets.token_hex(32)},f)
  except FileExistsError:pass
  self.key=json.loads(self.keyfile.read_text())
 def crypt(self,data,decrypt=False):
  with tempfile.NamedTemporaryFile(mode='w',delete=False) as key:
   key.write(self.key['password']);name=key.name
  try:
   return subprocess.run(['openssl','enc','-aes-256-cbc','-pbkdf2','-iter','200000','-salt',*(['-d'] if decrypt else []),'-pass','file:'+name],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
  finally:os.unlink(name)
 def unpack(self,path):
  envelope=json.loads(Path(path).read_text());cipher=base64.b64decode(envelope['ciphertext'],validate=True);expected=hmac.new(bytes.fromhex(self.key['mac']),cipher,hashlib.sha256).hexdigest()
  if envelope.get('version')!=1 or not hmac.compare_digest(expected,envelope['mac']):raise ValueError('Invalid backup authentication')
  return json.loads(self.crypt(cipher,True))
 def verify(self,path):
  payload=self.unpack(path)
  with tempfile.TemporaryDirectory() as temp:
   db=Path(temp)/'accounts.sqlite3';db.write_bytes(base64.b64decode(payload['database'],validate=True));connection=sqlite3.connect(db)
   try:
    if connection.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Invalid SQLite backup')
    count=connection.execute('SELECT count(*) FROM users').fetchone()[0]
   finally:connection.close()
   if len(base64.b64decode(payload['key'],validate=True))!=32:raise ValueError('Invalid account key')
  return count
 def create(self):
  with tempfile.TemporaryDirectory() as temp:
   snap=Path(temp)/'accounts.sqlite3';source=sqlite3.connect(self.private/'accounts.sqlite3');target=sqlite3.connect(snap)
   try:source.backup(target)
   finally:source.close();target.close()
   payload=json.dumps({'database':base64.b64encode(snap.read_bytes()).decode(),'key':base64.b64encode((self.private/'account.key').read_bytes()).decode(),'createdAt':time.time()}).encode()
  cipher=self.crypt(payload);out=self.destination/('accounts-'+time.strftime('%Y%m%d-%H%M%S')+'.aybak');envelope={'version':1,'ciphertext':base64.b64encode(cipher).decode(),'mac':hmac.new(bytes.fromhex(self.key['mac']),cipher,hashlib.sha256).hexdigest()};temp=out.with_suffix('.tmp');temp.write_text(json.dumps(envelope));os.chmod(temp,0o600);self.verify(temp);temp.replace(out)
  for old in sorted(self.destination.glob('*.aybak'),key=lambda p:p.stat().st_mtime,reverse=True)[14:]:old.unlink()
  return out
 def restore(self,path,destination):
  target=Path(destination)
  if target.exists():raise ValueError('Restore destination must not exist')
  self.verify(path);payload=self.unpack(path);target.mkdir(mode=0o700,parents=True);(target/'accounts.sqlite3').write_bytes(base64.b64decode(payload['database']));(target/'account.key').write_bytes(base64.b64decode(payload['key']))
  for f in target.iterdir():os.chmod(f,0o600)
 def start(self):
  def loop():
   while True:
    try:
     files=list(self.destination.glob('*.aybak'))
     if not files or time.time()-max(p.stat().st_mtime for p in files)>86400:self.create()
    except Exception:print('Local account backup verification failed',flush=True)
    time.sleep(3600)
  threading.Thread(target=loop,daemon=True).start()
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('action',choices=['create','check','restore']);p.add_argument('--source');p.add_argument('--output');args=p.parse_args();b=Backups(ROOT/'private',ROOT/'private-backups')
 if args.action=='create':print(b.create())
 elif args.action=='check':print('Verified users:',b.verify(args.source or max(b.destination.glob('*.aybak'),key=lambda p:p.stat().st_mtime)))
 else:b.restore(args.source,args.output);print('Restored into a new directory')
