<?php
/* Administration uses the existing verified owner account; no public setup route. */
declare(strict_types=1);
define('AY_NEWSLETTER_LIBRARY',true);
require_once __DIR__.'/newsletter.php';
function admin_authorized(array $user): bool {
 $owner = getenv('AY_ADMIN_EMAIL');
 return is_string($owner) && $owner !== '' && strtolower($user['email'])===strtolower($owner);
}
function admin_require(bool $write): array {
 $user=require_user($write);
 if(!admin_authorized($user))api_fail(403,'У этого профиля нет доступа к административной панели.');
 return $user;
}
function admin_rows(string $entity): array {
 if($entity==='users')return accounts_transaction(function(array &$db){return array_values(array_map(fn($row)=>['id'=>$row['id'],'email'=>$row['email'],'name'=>$row['name'],'created'=>$row['created']],$db['users']));});
 if($entity==='subscribers')return newsletter_transaction(function(array &$rows){return array_values(array_map(fn($row)=>['id'=>$row['email'],'email'=>$row['email'],'name'=>$row['name']??'','created'=>$row['created']],$rows));});
 api_fail(400,'Неизвестный список.');
}
function admin_original(array $row,array $input): void {
 if($row['email']!==($input['originalEmail']??null)||$row['name']!==($input['originalName']??null))api_fail(409,'Запись уже изменена. Обновите список.');
}
function admin_update(array $input): array {
 foreach(['id','name','email','entity'] as $key)if(!is_string($input[$key]??null))api_fail(400,'Некорректные данные.');
 $id=$input['id'];$name=trim($input['name']);$email=strtolower(trim($input['email']));newsletter_validate($email,$name);
 if($input['entity']==='users'){
  if(!valid_name($name))api_fail(400,'Укажите имя длиной до 60 символов.');
  accounts_transaction(function(array &$db)use($id,$name,$email,$input){
   if(!isset($db['users'][$id]))api_fail(404,'Запись не найдена.');
   $row=$db['users'][$id];admin_original($row,$input);
   if(admin_authorized($row)&&$email!==$row['email'])api_fail(400,'Адрес администратора изменяется отдельно в настройках доступа.');
   foreach($db['users'] as $other)if($other['id']!==$id&&strtolower($other['email'])===$email)api_fail(409,'Этот адрес уже есть в списке.');
   $db['users'][$id]['name']=$name;$db['users'][$id]['email']=$email;
   if($email!==$row['email']){
    foreach($db['sessions'] as $key=>$session)if($session['userId']===$id)unset($db['sessions'][$key]);
    foreach($db['challenges'] as $key=>$challenge)if(in_array($challenge['email'],[$row['email'],$email],true))unset($db['challenges'][$key]);
   }
  });
 }elseif($input['entity']==='subscribers'){
  newsletter_transaction(function(array &$rows)use($id,$name,$email,$input){
   if(!isset($rows[$id]))api_fail(404,'Запись не найдена.');
   $row=$rows[$id];admin_original($row,$input);
   if($email!==$id&&isset($rows[$email]))api_fail(409,'Этот адрес уже есть в списке.');
   $row['name']=$name;$row['email']=$email;unset($rows[$id]);$rows[$email]=$row;
  });
 }else api_fail(400,'Неизвестный список.');
 return ['ok'=>true];
}
function admin_csv(string $entity): string {
 $rows=admin_rows($entity);$stream=fopen('php://temp','w+');
 fputcsv($stream,['Email','Имя',$entity==='users'?'Дата регистрации':'Дата подписки'],';','"','');
 foreach($rows as $row){
  $date=is_numeric($row['created'])?gmdate('Y-m-d H:i:s',(int)$row['created']).' UTC':(string)$row['created'];
  $cells=[$row['email'],$row['name'],$date];
  foreach($cells as &$cell)if(preg_match('/^[\s]*[=+@-]/u',$cell))$cell="'".$cell;
  unset($cell);fputcsv($stream,$cells,';','"','');
 }
 rewind($stream);$content="\xEF\xBB\xBF".stream_get_contents($stream);fclose($stream);return $content;
}
function run_admin_api(): void {
 newsletter_host();header('X-Robots-Tag: noindex, nofollow');
 $method=$_SERVER['REQUEST_METHOD']??'GET';if(!in_array($method,['GET','POST'],true))api_fail(405,'Метод недоступен.');
 $write=$method==='POST';$input=[];
 if(isset($_SERVER['HTTP_SEC_FETCH_SITE'])&&!in_array($_SERVER['HTTP_SEC_FETCH_SITE'],['none','same-origin'],true))api_fail(403,'Недопустимый источник запроса.');
 if($write){
  if(!in_array($_SERVER['HTTP_ORIGIN']??'',['https://dalekozashli.ru','https://www.dalekozashli.ru'],true))api_fail(403,'Недопустимый источник запроса.');
  if(explode(';',$_SERVER['CONTENT_TYPE']??'')[0]!=='application/json')api_fail(415,'Требуется JSON.');
  if((int)($_SERVER['CONTENT_LENGTH']??0)>4096)api_fail(413,'Слишком большой запрос.');
  $raw=file_get_contents('php://input',false,null,0,4097);if(strlen($raw)>4096)api_fail(413,'Слишком большой запрос.');
  $input=json_decode($raw,true,512,JSON_THROW_ON_ERROR);if(!is_array($input))api_fail(400,'Некорректные данные.');
 }
 $action=$_GET['action']??'session';
 if($action==='session'&&!$write){$session=current_session();$allowed=$session&&admin_authorized($session['user']);api_reply(['authenticated'=>(bool)$allowed,'csrf'=>$allowed?$session['csrf']:null,'needsSetup'=>false,'loginMode'=>'account','forbidden'=>(bool)($session&&!$allowed)]);}
 admin_require($write);
 if($action==='records'&&!$write)api_reply(['users'=>admin_rows('users'),'subscribers'=>admin_rows('subscribers')]);
 if($action==='update'&&$write)api_reply(admin_update($input));
 if($action==='logout'&&$write){$digest=digest_value(session_token());accounts_transaction(function(array &$db)use($digest){unset($db['sessions'][$digest]);});setcookie('ay_session','',['expires'=>time()-3600,'path'=>'/ay/','secure'=>true,'httponly'=>true,'samesite'=>'Lax']);api_reply(['ok'=>true]);}
 if($action==='export'&&!$write){$entity=$_GET['list']??'';if(!in_array($entity,['users','subscribers'],true))api_fail(400,'Неизвестный список.');$csv=admin_csv($entity);header('Content-Type: text/csv; charset=utf-8');header('Content-Disposition: attachment; filename="'.$entity.'.csv"');echo $csv;exit;}
 api_fail(404,'Страница не найдена.');
}
if(!defined('AY_ADMIN_TEST')){
 try{run_admin_api();}
 catch(AccountApiError $e){api_reply(['error'=>$e->getMessage()],$e->status);}
 catch(JsonException $e){api_reply(['error'=>'Некорректные данные.'],400);}
 catch(Throwable $e){api_reply(['error'=>'Не удалось выполнить действие. Повторите попытку.'],503);}
}
