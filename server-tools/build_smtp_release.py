from pathlib import Path
import base64,json,zipfile,os,secrets
ROOT=Path(__file__).resolve().parents[1]
config=json.loads((ROOT/'private/smtp.json').read_text())
assert config['username']==config['from']=='noreply@dalekozashli.ru' and config['host']=='smtp.majordomo.ru'
name='smtp-transfer-'+secrets.token_hex(12)+'.php'
# Runs only when included by the existing mail handler; direct HTTP access is denied.
bootstrap='''<?php
declare(strict_types=1);
if(realpath($_SERVER['SCRIPT_FILENAME']??'')===__FILE__){http_response_code(403);exit;}
$target=private_root().'/smtp.json';
if(!is_file($target)){
 $payload=base64_decode('PAYLOAD',true);$value=json_decode($payload,true,512,JSON_THROW_ON_ERROR);
 if(($value['username']??'')!=='noreply@dalekozashli.ru'||($value['from']??'')!==$value['username'])throw new RuntimeException('Invalid mail setup');
 $temp=$target.'.'.bin2hex(random_bytes(12)).'.tmp';$fd=fopen($temp,'x');if(!$fd)throw new RuntimeException('Cannot prepare mail setup');
 try{chmod($temp,0600);if(fwrite($fd,$payload)!==strlen($payload))throw new RuntimeException('Cannot save mail setup');}finally{fclose($fd);}
 if(!rename($temp,$target)){unlink($temp);throw new RuntimeException('Cannot activate mail setup');}
}
if(!unlink(__FILE__))throw new RuntimeException('Cannot remove mail transfer');
'''.replace('PAYLOAD',base64.b64encode(json.dumps(config).encode()).decode())
account=(ROOT/'dist/api/account.php').read_text()
needle=" $smtpFile=private_root().'/smtp.json';"
assert needle in account
account=account.replace(needle," $transfer=__DIR__.'/"+name+"';if(is_file($transfer))require $transfer;\n"+needle)
output=ROOT/'private'/'smtp-release.zip'
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('ay/api/account.php',account);z.writestr('ay/api/'+name,bootstrap)
 z.write(ROOT/'dist/api/smtp.php','ay/api/smtp.php')
 for p in (ROOT/'dist/vendor/phpmailer').iterdir():z.write(p,'ay/vendor/phpmailer/'+p.name)
os.chmod(output,0o600)
(ROOT/'private'/'smtp-release-meta.json').write_text(json.dumps({'transfer':name,'archive':str(output)}))
os.chmod(ROOT/'private'/'smtp-release-meta.json',0o600)
print('Private SMTP release prepared: 9 small files; no books or user databases.')
