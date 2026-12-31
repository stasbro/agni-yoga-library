<?php
declare(strict_types=1);
if(!defined('AY_ACCOUNT_TEST'))define('AY_ACCOUNT_TEST',true);
require_once __DIR__.'/account.php';
function newsletter_transaction(callable $callback) {
 return json_transaction('newsletter',['subscribers'=>[]],function(array &$data)use($callback){
  if(!isset($data['subscribers'])||!is_array($data['subscribers']))api_fail(503,'Формат списка подписчиков требует проверки. Данные сохранены.');
  return $callback($data['subscribers']);
 });
}
function newsletter_validate(string $email,string $name): void {
 if(strlen($email)>254||!filter_var($email,FILTER_VALIDATE_EMAIL))api_fail(400,'Введите корректный электронный адрес.');
 if(text_length($name)>120||preg_match('/[\x00-\x1f\x7f]/',$name))api_fail(400,'Некорректное имя.');
}
function newsletter_save(string $email,string $name): array {
 $email=strtolower(trim($email));$name=trim($name);newsletter_validate($email,$name);
 newsletter_transaction(function(array &$rows)use($email,$name){
  if(isset($rows[$email])){if($name!=='')$rows[$email]['name']=$name;}
  else $rows[$email]=['email'=>$email,'name'=>$name,'created'=>gmdate('Y-m-d H:i:s')];
 });
 return ['ok'=>true];
}
function newsletter_host(): void {
 if(!in_array(strtolower(explode(':',$_SERVER['HTTP_HOST']??'')[0]),['dalekozashli.ru','www.dalekozashli.ru'],true))api_fail(403,'Недопустимый адрес сервера.');
}
if(!defined('AY_NEWSLETTER_LIBRARY')){
 try {
  newsletter_host();
  if(($_SERVER['REQUEST_METHOD']??'GET')!=='POST')api_fail(405,'Метод недоступен.');
  if(!in_array($_SERVER['HTTP_ORIGIN']??'',['https://dalekozashli.ru','https://www.dalekozashli.ru'],true))api_fail(403,'Недопустимый источник запроса.');
  if(explode(';',$_SERVER['CONTENT_TYPE']??'')[0]!=='application/x-www-form-urlencoded')api_fail(415,'Некорректная форма.');
  $size=(int)($_SERVER['CONTENT_LENGTH']??0);if($size<1||$size>2048)api_fail(413,'Некорректный размер запроса.');
  $key=digest_value($_SERVER['REMOTE_ADDR']??'');$now=time();
  json_transaction('newsletter-requests',[],function(array &$rows)use($key,$now){
   $rows=array_values(array_filter($rows,fn($r)=>$r['created']>$now-3600));
   if(count($rows)>=1000||count(array_filter($rows,fn($r)=>$r['ip']===$key))>=10)api_fail(429,'Слишком много запросов. Повторите позже.');
   $rows[]=['ip'=>$key,'created'=>$now];
  });
  if(!is_string($_POST['email']??null)||!is_string($_POST['name']??''))api_fail(400,'Некорректная форма.');
  api_reply(newsletter_save($_POST['email'],$_POST['name']??''));
 }catch(AccountApiError $e){api_reply(['error'=>$e->getMessage()],$e->status);}
 catch(Throwable $e){api_reply(['error'=>'Не удалось сохранить адрес. Повторите попытку.'],503);}
}
