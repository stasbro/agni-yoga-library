<?php
declare(strict_types=1);
define('AY_ACCOUNT_TEST',true);
$dir=sys_get_temp_dir().'/ay-php-test-'.bin2hex(random_bytes(8));mkdir($dir,0700,true);
putenv('AY_PRIVATE_DIR='.$dir);putenv('AY_TEST_OUTBOX='.$dir.'/outbox');
require __DIR__.'/../dist/api/account.php';
function check($value,string $message): void {if(!$value)throw new RuntimeException($message);}
function expect_error(callable $callback,int $status): void {try{$callback();}catch(AccountApiError $error){check($error->status===$status,'Unexpected error status');return;}throw new RuntimeException('Expected error');}
$_SERVER['REMOTE_ADDR']='127.0.0.1';
expect_error(function(){request_code(['email'=>'absent@example.test','mode'=>'login']);},404);
$request=request_code(['email'=>'reader@example.test','name'=>'Читатель','mode'=>'register']);
$mail=json_decode(trim(file_get_contents($dir.'/outbox')),true);check(preg_match('/^\d{5}$/',$mail['code'])===1,'Code length');
check(strpos($mail['headers']['Content-Type'],'multipart/alternative')===0,'Multipart mail');check(strpos($mail['body'],'text/plain; charset=UTF-8')!==false&&strpos($mail['body'],'text/html; charset=UTF-8')!==false,'Both mail parts');$parts=explode("\r\n\r\n",$mail['body']);check(strpos(base64_decode(explode('--ay-',$parts[2])[0]),'font-size:56px')!==false,'Large HTML code');
$wrong=$mail['code']==='11111'?'22222':'11111';expect_error(function()use($request,$wrong){verify_code(['challenge'=>$request['challenge'],'code'=>$wrong]);},400);
$result=verify_code(['challenge'=>$request['challenge'],'code'=>$mail['code']]);check($result['user']['name']==='Читатель','Verified user');
expect_error(function()use($request,$mail){verify_code(['challenge'=>$request['challenge'],'code'=>$mail['code']]);},400);
expect_error(function(){request_code(['email'=>'reader@example.test','name'=>'Другое имя','mode'=>'register']);},429);
$user=$result['user'];$testToken=bin2hex(random_bytes(32));$digest=digest_value($testToken);accounts_transaction(function(array &$db)use($digest,$user,$result){$db['sessions'][$digest]=['userId'=>$user['id'],'csrf'=>$result['csrf'],'expires'=>time()+1000];});$_COOKIE['ay_session']=$testToken;
check(current_session()['user']['email']==='reader@example.test','Session lookup');expect_error(function(){require_user(true);},403);$_SERVER['HTTP_X_CSRF_TOKEN']=$result['csrf'];check(require_user(true)['id']===$user['id'],'CSRF');
$state=['favorites'=>[['url'=>'/u','hash'=>'#worlds/157/1','text'=>'Текст','formattedHTML'=>'<p>Текст</p>']],'library'=>['categories'=>[['id'=>'c','name'=>'Категория']],'removedCategories'=>[],'items'=>['/u'=>['category'=>'c','annotations'=>[['id'=>'n','start'=>0,'end'=>5,'quote'=>'Текст','comment'=>'Комментарий']]]]]];
check(state_operation($user,true,['revision'=>0,'state'=>$state])['revision']===1,'Save state');check(state_operation($user,false,[])['state']===$state,'State roundtrip');expect_error(function()use($user,$state){state_operation($user,true,['revision'=>0,'state'=>$state]);},409);check(state_operation(['id'=>bin2hex(random_bytes(18))],false,[])['revision']===0,'Account isolation');
$state['favorites'][0]['hash']='javascript:alert(1)';expect_error(function()use($state){validate_state($state);},400);
$request2=request_code(['email'=>'other@example.test','name'=>'Другой','mode'=>'register']);$rows=file($dir.'/outbox');$mail2=json_decode(trim(end($rows)),true);accounts_transaction(function(array &$db)use($request2){$db['challenges'][$request2['challenge']]['expires']=time()-1;});expect_error(function()use($request2,$mail2){verify_code(['challenge'=>$request2['challenge'],'code'=>$mail2['code']]);},400);
$request3=request_code(['email'=>'attempts@example.test','name'=>'Тест','mode'=>'register']);$rows=file($dir.'/outbox');$mail3=json_decode(trim(end($rows)),true);$wrong=$mail3['code']==='11111'?'22222':'11111';for($i=0;$i<5;$i++)expect_error(function()use($request3,$wrong){verify_code(['challenge'=>$request3['challenge'],'code'=>$wrong]);},400);expect_error(function()use($request3,$mail3){verify_code(['challenge'=>$request3['challenge'],'code'=>$mail3['code']]);},429);
$_SERVER['HTTP_X_ACCOUNT_ID']='different-account';expect_error(function(){require_user(false);},409);unset($_SERVER['HTTP_X_ACCOUNT_ID']);
$invalid=['favorites'=>[['url'=>'/paragraph','text'=>'Текст','hash'=>'#read/../../private']],'library'=>['categories'=>[],'items'=>[]]];
expect_error(function()use($invalid){validate_state($invalid);},400);
$invalid['favorites'][0]['hash']='#read/67/2';$invalid['library']['items']=['__proto__'=>['annotations'=>[]]];
expect_error(function()use($invalid){validate_state($invalid);},400);
$invalid['library']['items']=['/paragraph'=>['annotations'=>[['id'=>'n','quote'=>'Текст','start'=>-1,'end'=>5]]]];
expect_error(function()use($invalid){validate_state($invalid);},400);
$_SERVER['REMOTE_ADDR']='127.0.0.2';
for($i=0;$i<15;$i++)expect_error(function()use($i){request_code(['email'=>'absent'.$i.'@example.test','mode'=>'login']);},404);
expect_error(function(){request_code(['email'=>'absent@example.test','mode'=>'login']);},429);
echo "PASS: PHP codes, replay, throttling, sessions, CSRF, account isolation, state validation, conflicts, expiry and attempts\n";
