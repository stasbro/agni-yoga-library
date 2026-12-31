<?php
/* Passwordless accounts for the existing shared PHP hosting. */
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, private');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: same-origin');
final class AccountApiError extends RuntimeException {
 public $status; public $extra;
 public function __construct(int $status,string $message,array $extra=[]) { parent::__construct($message);$this->status=$status;$this->extra=$extra; }
}
function api_fail(int $status,string $message,array $extra=[]): void { throw new AccountApiError($status,$message,$extra); }
function api_reply(array $value,int $status=200): void { http_response_code($status);echo json_encode($value,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);exit; }
function private_root(): string {
 static $root=null;if($root!==null)return $root;
 $root=getenv('AY_PRIVATE_DIR')?:dirname(__DIR__,3).'/.ay-accounts';
 if(!is_dir($root)&&!mkdir($root,0700,true)&&!is_dir($root))api_fail(503,'Не удалось открыть хранилище профилей');
 @chmod($root,0700);return $root;
}
function json_transaction(string $name,array $initial,callable $callback) {
 $path=private_root().'/'.$name.'.json';$lock=fopen($path.'.lock','c');
 if(!$lock||!flock($lock,LOCK_EX))api_fail(503,'Хранилище профилей временно недоступно');
 @chmod($path.'.lock',0600);
 try {
  $data=is_file($path)?json_decode((string)file_get_contents($path),true,512,JSON_THROW_ON_ERROR):$initial;
  if(!is_array($data))throw new RuntimeException('Invalid storage');
  $before=$data;$result=$callback($data);
  if($data!==$before||!is_file($path)) {
   $temp=$path.'.'.bin2hex(random_bytes(8)).'.tmp';$payload=json_encode($data,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);
   if(file_put_contents($temp,$payload)!==strlen($payload))throw new RuntimeException('Cannot save storage');
   @chmod($temp,0600);if(!rename($temp,$path)){@unlink($temp);throw new RuntimeException('Cannot replace storage');}
  }
  return $result;
 } finally {flock($lock,LOCK_UN);fclose($lock);}
}
function accounts_transaction(callable $callback) {
 return json_transaction('accounts',['users'=>[],'challenges'=>[],'sessions'=>[]],function(array &$db)use($callback){
  $now=time();foreach($db['sessions'] as $id=>$session)if($session['expires']<=$now)unset($db['sessions'][$id]);
  foreach($db['challenges'] as $id=>$challenge)if($challenge['created']<$now-86400)unset($db['challenges'][$id]);
  return $callback($db);
 });
}
function digest_value(string $value): string {
 static $secret=null;
 if($secret===null){$secret=json_transaction('secret',[],function(array &$data){if(!isset($data['key']))$data['key']=bin2hex(random_bytes(32));return $data['key'];});}
 return hash_hmac('sha256',$value,$secret);
}
function session_token(): string {return is_string($_COOKIE['ay_session']??null)?$_COOKIE['ay_session']:'';}
function public_user(array $user): array {return ['id'=>$user['id'],'email'=>$user['email'],'name'=>$user['name']];}
function current_session(): ?array {
 $digest=digest_value(session_token());
 return accounts_transaction(function(array &$db)use($digest){$session=$db['sessions'][$digest]??null;if(!$session||!isset($db['users'][$session['userId']]))return null;return ['user'=>$db['users'][$session['userId']],'csrf'=>$session['csrf']];});
}
function require_user(bool $write): array {
 $session=current_session();if(!$session)api_fail(401,'Войдите в профиль');
 $expected=$_SERVER['HTTP_X_ACCOUNT_ID']??'';if($expected!==''&&$expected!==$session['user']['id'])api_fail(409,'Профиль изменился. Войдите снова');
 if($write&&!hash_equals($session['csrf'],$_SERVER['HTTP_X_CSRF_TOKEN']??''))api_fail(403,'Обновите страницу и повторите попытку');
 return $session['user'];
}
function text_length(string $value): int {return preg_match_all('/./us',$value,$matches)?:0;}
function valid_name(string $name): bool {return text_length($name)>=1&&text_length($name)<=60&&!preg_match('/[\x00-\x1f\x7f]/',$name);}
function send_code_mail(string $email,string $code): bool {
 $from=getenv('AY_MAIL_FROM')?:'noreply@dalekozashli.ru';
 if(!filter_var($from,FILTER_VALIDATE_EMAIL)||preg_match('/[\r\n]/',$from))return false;
 $subject='=?UTF-8?B?'.base64_encode('Код входа в библиотеку').'?=';
 $plain="Библиотека Агни Йоги\nЦентр авторизации\n\nВаш код: $code\nДействует 10 минут. Никому не сообщайте его. Если вы не запрашивали вход, просто проигнорируйте письмо.\n\nБиблиотека Агни-Йоги\nhttps://dalekozashli.ru/ay/";
 $html='<html lang="ru"><body style="margin:0;background:#faf9f5;color:#3d3d3a;font-family:Arial,sans-serif"><div style="max-width:520px;margin:32px auto;padding:32px"><h1 style="font-size:24px;font-weight:400;color:#df7957">Библиотека Агни Йоги</h1><p>Центр авторизации</p><p style="margin-top:36px">Ваш код:</p><div style="font-size:56px;font-weight:700;letter-spacing:8px;line-height:1.3">'.$code.'</div><p style="line-height:1.6">Действует 10 минут. Никому не сообщайте его. Если вы не запрашивали вход, просто проигнорируйте письмо.</p><p style="margin-top:36px">Библиотека Агни-Йоги<br><a href="https://dalekozashli.ru/ay/" style="color:#df7957">https://dalekozashli.ru/ay/</a></p></div></body></html>';
 $boundary='ay-'.bin2hex(random_bytes(18));
 $body='--'.$boundary."\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n".chunk_split(base64_encode($plain)).'--'.$boundary."\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n".chunk_split(base64_encode($html)).'--'.$boundary."--\r\n";
 $headers=['From'=>'=?UTF-8?B?'.base64_encode('Библиотека Агни Йоги').'?= <'.$from.'>','MIME-Version'=>'1.0','Content-Type'=>'multipart/alternative; boundary="'.$boundary.'"'];
 /* The isolated test harness can capture mail; no HTTP action enables it. */
 if(defined('AY_ACCOUNT_TEST')&&AY_ACCOUNT_TEST===true&&getenv('AY_TEST_OUTBOX'))return file_put_contents(getenv('AY_TEST_OUTBOX'),json_encode(['to'=>$email,'code'=>$code,'body'=>$body,'headers'=>$headers],JSON_UNESCAPED_UNICODE)."\n",FILE_APPEND)!==false;
 $smtpFile=private_root().'/smtp.json';if(is_file($smtpFile)){try{$config=json_decode((string)file_get_contents($smtpFile),true,512,JSON_THROW_ON_ERROR);require_once __DIR__.'/smtp.php';return is_array($config)&&send_smtp_message($config,$email,$plain,$html);}catch(Throwable $error){return false;}}
 if(!function_exists('mail'))return false;
 return @mail($email,$subject,$body,$headers,'-f'.$from);
}
function record_auth_request(string $ip,int $now): void {
 $key=digest_value($ip);
 $allowed=json_transaction('auth-requests',[],function(array &$requests)use($key,$now){
  $requests=array_values(array_filter($requests,fn($row)=>$row['created']>$now-3600));
  if(count($requests)>=180||count(array_filter($requests,fn($row)=>$row['ip']===$key))>=15)return false;
  $requests[]=['ip'=>$key,'created'=>$now];return true;
 });
 if(!$allowed)api_fail(429,'Слишком много запросов. Попробуйте позже');
}
function request_code(array $data): array {
 $email=strtolower(trim((string)($data['email']??'')));$name=trim((string)($data['name']??''));$ip=$_SERVER['REMOTE_ADDR']??'';$now=time();
 if(strlen($email)>254||!filter_var($email,FILTER_VALIDATE_EMAIL))api_fail(400,'Укажите корректный адрес электронной почты',['field'=>'email']);
 if(($data['mode']??'')==='register'&&!valid_name($name))api_fail(400,'Укажите имя длиной до 60 символов',['field'=>'name']);
 if($name!==''&&!valid_name($name))api_fail(400,'Укажите имя длиной до 60 символов',['field'=>'name']);
 $mode=(string)($data['mode']??'register');
 if(!in_array($mode,['login','register'],true))api_fail(400,'Некорректный способ входа');
 record_auth_request($ip,$now);
 $id=bin2hex(random_bytes(24));$code=(string)random_int(10000,99999);$digest=digest_value($id.':'.$code);
 accounts_transaction(function(array &$db)use($email,$name,$ip,$now,$id,$digest,$mode){
  if($mode==='login'){ $found=false;foreach($db['users'] as $user)if($user['email']===$email){$found=true;break;}if(!$found)api_fail(404,'Такой адрес не найден или проверьте правильность ввода электронной почты',['field'=>'email']);}
  $perIp=0;$perEmail=0;$last=0;$total=0;
  foreach($db['challenges'] as $row){if($row['created']>$now-3600){$total++;if($row['ip']===$ip)$perIp++;if($row['email']===$email)$perEmail++;}if($row['email']===$email)$last=max($last,$row['created']);}
  if($perIp>=15||$perEmail>=6||$total>=180)api_fail(429,'Слишком много запросов. Попробуйте позже');
  if($last&&$now-$last<60)api_fail(429,'Новый код можно запросить через минуту',['retryAfter'=>60-$now+$last]);
  $db['challenges'][$id]=['email'=>$email,'name'=>$name,'digest'=>$digest,'created'=>$now,'expires'=>$now+600,'attempts'=>0,'used'=>false,'ip'=>$ip];
 });
 if(!send_code_mail($email,$code)){accounts_transaction(function(array &$db)use($id){unset($db['challenges'][$id]);});api_fail(503,'Не удалось отправить письмо. Попробуйте позже');}
 return ['challenge'=>$id,'expiresIn'=>600,'retryAfter'=>60];
}
function verify_code(array $data): array {
 $id=(string)($data['challenge']??'');$code=(string)($data['code']??'');$now=time();$digest=digest_value($id.':'.$code);$token=bin2hex(random_bytes(32));$tokenDigest=digest_value($token);$oldDigest=digest_value(session_token());$csrf=bin2hex(random_bytes(24));
 $result=accounts_transaction(function(array &$db)use($id,$code,$now,$digest,$tokenDigest,$oldDigest,$csrf){
  $row=$db['challenges'][$id]??null;
  if(!$row||$row['used']||$row['expires']<=$now)api_fail(400,'Код истёк. Запросите новый');
  if($row['attempts']>=5)api_fail(429,'Попытки закончились. Запросите новый код');
  $db['challenges'][$id]['attempts']++;
  if(!preg_match('/^\d{5}$/D',$code)||!hash_equals($row['digest'],$digest))return ['error'=>'Неверный код','status'=>400,'attemptsLeft'=>max(0,4-$row['attempts'])];
  $user=null;foreach($db['users'] as $candidate)if($candidate['email']===$row['email']){$user=$candidate;break;}
  if(!$user){if(!valid_name($row['name']))return ['error'=>'Для первого входа укажите имя во вкладке «Регистрация»','status'=>400];$user=['id'=>bin2hex(random_bytes(18)),'email'=>$row['email'],'name'=>$row['name'],'created'=>$now];$db['users'][$user['id']]=$user;}
  foreach($db['challenges'] as $key=>$challenge)if($challenge['email']===$row['email'])$db['challenges'][$key]['used']=true;
  unset($db['sessions'][$oldDigest]);$db['sessions'][$tokenDigest]=['userId'=>$user['id'],'csrf'=>$csrf,'expires'=>$now+2592000];
  return ['user'=>public_user($user),'csrf'=>$csrf];
 });
 if(isset($result['error']))api_fail($result['status'],$result['error'],isset($result['attemptsLeft'])?['attemptsLeft'=>$result['attemptsLeft']]:[]);
 setcookie('ay_session',$token,['expires'=>$now+2592000,'path'=>'/ay/','secure'=>true,'httponly'=>true,'samesite'=>'Lax']);return $result;
}
function empty_state(): array {return ['favorites'=>[],'library'=>['categories'=>[],'removedCategories'=>[],'items'=>new stdClass()]];}
function safe_state_key($value): bool {
 return is_string($value)&&$value!==''&&strlen($value)<=2000&&!in_array($value,['__proto__','prototype','constructor'],true)&&!preg_match('/[\x00-\x1f\x7f]/',$value);
}
function validate_state($state): void {
 if(!is_array($state)||!is_array($state['favorites']??null)||count($state['favorites'])>5000)api_fail(400,'Некорректный формат избранного');
 foreach($state['favorites'] as $row){
  if(!is_array($row)||!safe_state_key($row['url']??null)||!is_string($row['text']??null)||strlen($row['text'])>1500000||!is_string($row['hash']??null)||!preg_match('~^(?:\#(?:read|worlds|worlds-page|notebook)/[0-9]+(?:/[0-9]+){0,2}|\#collection/[0-9]+/post%3D[0-9]+)$~D',$row['hash']))api_fail(400,'Некорректная карточка');
  foreach(['book','title','date','coordinate','roman','navLabel','displayTitle'] as $key)if(isset($row[$key])&&(!is_string($row[$key])||strlen($row[$key])>10000))api_fail(400,'Некорректный заголовок карточки');
  if(isset($row['number'])&&(!is_string($row['number'])&&!is_int($row['number'])||strlen((string)$row['number'])>100))api_fail(400,'Некорректный номер параграфа');
  foreach(['formattedHTML','html'] as $key)if(isset($row[$key])&&(!is_string($row[$key])||strlen($row[$key])>1500000))api_fail(400,'Некорректное оформление карточки');
 }
 $library=$state['library']??null;
 if(!is_array($library)||!is_array($library['categories']??null)||!is_array($library['items']??null)||!is_array($library['removedCategories']??[]))api_fail(400,'Некорректный формат папок');
 if(count($library['categories'])>500||count($library['items'])>10000||count($library['removedCategories']??[])>500)api_fail(400,'Слишком много записей');
 foreach(array_merge($library['categories'],$library['removedCategories']??[]) as $category){
  if(!is_array($category)||!safe_state_key($category['id']??null)||!is_string($category['name']??null)||text_length($category['name'])<1||text_length($category['name'])>100)api_fail(400,'Некорректная папка');
 }
 foreach($library['items'] as $key=>$item){
  if(!safe_state_key($key)||!is_array($item)||!is_string($item['category']??'')||strlen($item['category']??'')>2000||!is_array($item['annotations']??[])||count($item['annotations']??[])>1000)api_fail(400,'Некорректные пометки');
  foreach($item['annotations']??[] as $note){
   if(!is_array($note)||!safe_state_key($note['id']??null)||!is_string($note['quote']??null)||strlen($note['quote'])>1500000||!is_int($note['start']??null)||!is_int($note['end']??null)||$note['start']<0||$note['end']<=$note['start']||$note['end']>10000000||!is_string($note['comment']??'')||text_length($note['comment']??'')>10000)api_fail(400,'Некорректный комментарий');
  }
 }
}
function state_operation(array $user,bool $write,array $input): array {
 if($write){validate_state($input['state']??null);if(strlen(json_encode($input['state'],JSON_UNESCAPED_UNICODE))>5242880)api_fail(413,'Избранное слишком велико для синхронизации');}
 return json_transaction('state-'.$user['id'],['revision'=>0,'state'=>empty_state()],function(array &$data)use($write,$input){
  if(!$write){$value=$data;if(empty($value['state']['library']['items']))$value['state']['library']['items']=new stdClass();return $value;}
  if(($input['revision']??null)!==$data['revision']){if(empty($data['state']['library']['items']))$data['state']['library']['items']=new stdClass();api_fail(409,'Избранное обновилось на другом устройстве',$data);}
  $data=['revision'=>$data['revision']+1,'state'=>$input['state']];return ['revision'=>$data['revision']];
 });
}
function run_account_api(): void {
 $host=strtolower(explode(':',$_SERVER['HTTP_HOST']??'')[0]);if(!in_array($host,['dalekozashli.ru','www.dalekozashli.ru'],true))api_fail(403,'Недопустимый адрес сервера');
 $method=$_SERVER['REQUEST_METHOD']??'GET';if(!in_array($method,['GET','POST'],true))api_fail(405,'Метод недоступен');$write=$method==='POST';$input=[];
 if($write){$origin=$_SERVER['HTTP_ORIGIN']??'';if(!in_array($origin,['https://dalekozashli.ru','https://www.dalekozashli.ru'],true))api_fail(403,'Недопустимый источник запроса');if(explode(';',$_SERVER['CONTENT_TYPE']??'')[0]!=='application/json')api_fail(415,'Требуется JSON');if((int)($_SERVER['CONTENT_LENGTH']??0)>5242880)api_fail(413,'Слишком большой запрос');$raw=file_get_contents('php://input',false,null,0,5242881);if(strlen($raw)>5242880)api_fail(413,'Слишком большой запрос');$input=json_decode($raw,true,512,JSON_THROW_ON_ERROR);if(!is_array($input))api_fail(400,'Некорректный запрос');}
 $action=$_GET['action']??'session';
 if($action==='session'&&!$write){$session=current_session();api_reply(['user'=>$session?public_user($session['user']):null,'csrf'=>$session?$session['csrf']:null,'mailMode'=>'mail']);}
 if($action==='request'&&$write)api_reply(request_code($input));
 if($action==='verify'&&$write)api_reply(verify_code($input));
 $user=require_user($write);
 if($action==='state')api_reply(state_operation($user,$write,$input));
 if($action==='profile'&&$write){$name=trim((string)($input['name']??''));if(!valid_name($name))api_fail(400,'Укажите имя длиной до 60 символов',['field'=>'name']);$result=accounts_transaction(function(array &$db)use($user,$name){$db['users'][$user['id']]['name']=$name;return public_user($db['users'][$user['id']]);});api_reply(['user'=>$result]);}
 if($action==='logout'&&$write){$digest=digest_value(session_token());accounts_transaction(function(array &$db)use($digest){unset($db['sessions'][$digest]);});setcookie('ay_session','',['expires'=>time()-3600,'path'=>'/ay/','secure'=>true,'httponly'=>true,'samesite'=>'Lax']);api_reply(['ok'=>true]);}
 api_fail(404,'Страница не найдена');
}
if(!defined('AY_ACCOUNT_TEST')){
 try {run_account_api();}
 catch(AccountApiError $error){api_reply(array_merge(['error'=>$error->getMessage()],$error->extra),$error->status);}
 catch(JsonException $error){api_reply(['error'=>'Некорректный запрос'],400);}
 catch(Throwable $error){error_log('AY account: '.$error->getMessage());api_reply(['error'=>'Сервис профиля временно недоступен'],503);}
}
