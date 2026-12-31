<?php
declare(strict_types=1);
define('AY_ADMIN_TEST',true);
putenv('AY_ADMIN_EMAIL=admin@example.invalid');
$dir=sys_get_temp_dir().'/ay-admin-test-'.bin2hex(random_bytes(8));mkdir($dir,0700,true);putenv('AY_PRIVATE_DIR='.$dir);
require __DIR__.'/../dist/api/admin.php';
function check($ok,string $message):void{if(!$ok)throw new RuntimeException($message);}
function expect_error(callable $fn,int $status):void{try{$fn();}catch(AccountApiError $e){check($e->status===$status,'Wrong status '.$e->status);return;}throw new RuntimeException('Expected denial');}
$owner=['id'=>'owner','name'=>'Owner','email'=>'admin@example.invalid','created'=>1700000000];
$reader=['id'=>'reader','name'=>'Reader','email'=>'reader@example.test','created'=>1700000000];
$token='fixture-admin-token';$_COOKIE['ay_session']=$token;$digest=digest_value($token);
accounts_transaction(function(array &$db)use($owner,$reader,$digest){$db['users']=['owner'=>$owner,'reader'=>$reader];$db['sessions'][$digest]=['userId'=>'owner','csrf'=>'fixture-csrf','expires'=>time()+3600];$db['sessions']['reader-session']=['userId'=>'reader','csrf'=>'other','expires'=>time()+3600];});
json_transaction('state-reader',[],function(array &$state){$state=['revision'=>7,'state'=>['favorites'=>['keep'],'bookmarks'=>['keep']]];});
$before=file_get_contents($dir.'/state-reader.json');
admin_require(false);expect_error(fn()=>admin_require(true),403);$_SERVER['HTTP_X_CSRF_TOKEN']='fixture-csrf';admin_require(true);
check(!admin_authorized($reader),'Regular reader must never be admin');
$_COOKIE['ay_session']='wrong';expect_error(fn()=>admin_require(false),401);$_COOKIE['ay_session']=$token;
admin_update(['entity'=>'users','id'=>'reader','name'=>'Updated','email'=>'updated@example.test','originalEmail'=>'reader@example.test','originalName'=>'Reader']);
check(file_get_contents($dir.'/state-reader.json')===$before,'Reading state must remain byte-identical');
accounts_transaction(function(array &$db){check(!isset($db['sessions']['reader-session']),'Revoke only changed reader session');check(count($db['users'])===2,'Keep every account');});
expect_error(fn()=>admin_update(['entity'=>'users','id'=>'owner','name'=>'Owner','email'=>'changed@example.test','originalEmail'=>'admin@example.invalid','originalName'=>'Owner']),400);
expect_error(fn()=>admin_update(['entity'=>'users','id'=>'reader','name'=>'Old','email'=>'old@example.test','originalEmail'=>'reader@example.test','originalName'=>'Reader']),409);
newsletter_save('subscriber@example.test','=FORMULA');newsletter_save('subscriber@example.test','');
check(count(admin_rows('subscribers'))===1,'Deduplicate subscriptions');check(count(admin_rows('users'))===2,'No automatic subscriptions for users');
$csv=admin_csv('subscribers');check(strpos($csv,"'=FORMULA")!==false,'CSV formula protection');check(strpos($csv,'updated@example.test')===false,'Lists must remain separate');
admin_update(['entity'=>'subscribers','id'=>'subscriber@example.test','name'=>'Changed subscriber','email'=>'new@example.test','originalEmail'=>'subscriber@example.test','originalName'=>'=FORMULA']);
check(admin_rows('subscribers')[0]['email']==='new@example.test','Subscriber update');
$visible=admin_rows('users');check(!isset($visible[0]['csrf'],$visible[0]['sessions']),'No authentication secrets in lists');
echo "PASS: PHP administrator authorization, CSRF, editing conflicts, preserved users/state, session revocation, independent subscriptions and CSV safety\n";
