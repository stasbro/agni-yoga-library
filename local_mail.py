"""Loopback-only SMTP inbox for local verification; never serves public mail."""
import asyncore, smtpd, threading, smtplib, os, ssl, secrets
from pathlib import Path
from email import policy
from email.parser import BytesParser
class InboxServer(smtpd.SMTPServer):
 def __init__(self,directory):
  self.directory=Path(directory);self.directory.mkdir(parents=True,exist_ok=True,mode=0o700);self.channels={}
  super().__init__(('127.0.0.1',1025),None,map=self.channels,decode_data=False)
 def process_message(self,peer,mailfrom,rcpttos,data,**kwargs):
  path=self.directory/(secrets.token_hex(12)+'.eml')
  with open(path,'xb') as f:f.write(data)
  os.chmod(path,0o600)
 def start(self):threading.Thread(target=lambda:asyncore.loop(timeout=.2,map=self.channels),daemon=True).start()
def send_mail(message):
 host=os.environ.get('AY_SMTP_HOST','127.0.0.1');port=int(os.environ.get('AY_SMTP_PORT','1025' if host=='127.0.0.1' else '587'))
 local=host in ('127.0.0.1','localhost');context=ssl.create_default_context()
 cls=smtplib.SMTP_SSL if port==465 else smtplib.SMTP
 with cls(host,port,timeout=15,**({'context':context} if port==465 else {})) as client:
  if not local and port!=465:client.starttls(context=context)
  if os.environ.get('AY_SMTP_USER'):client.login(os.environ['AY_SMTP_USER'],os.environ['AY_SMTP_PASSWORD'])
  client.send_message(message)
def inbox_messages(directory):
 result=[]
 for path in sorted(Path(directory).glob('*.eml'),key=lambda p:p.stat().st_mtime,reverse=True)[:30]:
  message=BytesParser(policy=policy.default).parsebytes(path.read_bytes());result.append({'to':str(message['To']),'subject':str(message['Subject']),'text':(message.get_body(preferencelist=('plain',)) or message).get_content()})
 return result
