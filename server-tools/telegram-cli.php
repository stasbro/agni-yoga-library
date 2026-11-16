<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
date_default_timezone_set('Europe/Moscow');
$root=dirname(__DIR__);$private=getenv('AY_TELEGRAM_PRIVATE')?:dirname($root,2).'/.ay-telegram';
if(!is_dir($private)&&!mkdir($private,0700,true))throw new RuntimeException('Private directory unavailable');
chmod($private,0700);
$transfer=__DIR__.'/telegram-config-transfer.php';$configFile=$private.'/config.php';
if(is_file($transfer)){if(!rename($transfer,$configFile))throw new RuntimeException('Config migration failed');chmod($configFile,0600);}
$config=require $configFile;
function telegram(string $method,array $params):array{
 global $config;$ch=curl_init('https://api.telegram.org/bot'.$config['token'].'/'.$method);
 curl_setopt_array($ch,[CURLOPT_IPRESOLVE=>CURL_IPRESOLVE_V4,CURLOPT_POST=>true,CURLOPT_POSTFIELDS=>json_encode($params,JSON_UNESCAPED_UNICODE),CURLOPT_HTTPHEADER=>['Content-Type: application/json'],CURLOPT_RETURNTRANSFER=>true,CURLOPT_CONNECTTIMEOUT=>10,CURLOPT_TIMEOUT=>40]);
 $body=curl_exec($ch);$status=curl_getinfo($ch,CURLINFO_HTTP_CODE);$errno=curl_errno($ch);$err=str_replace($config['token'],'[redacted]',curl_error($ch));curl_close($ch);
 if($body===false)throw new RuntimeException('Telegram connection error '.$errno.': '.$err);
 $data=json_decode($body,true);if(!is_array($data))throw new RuntimeException('Telegram response uncertain');
 if(empty($data['ok']))throw new RuntimeException('Telegram rejected request: HTTP '.$status.' '.($data['description']??''));return $data['result'];
}
if(in_array('--check',$argv,true)){
 try{$me=telegram('getMe',[]);$chat=telegram('getChat',['chat_id'=>$config['channel']]);$member=telegram('getChatMember',['chat_id'=>$config['channel'],'user_id'=>$me['id']]);if(empty($member['can_post_messages']))throw new RuntimeException('Bot lacks channel publishing rights');$result=['ok'=>true,'bot'=>$me['username'],'channel'=>$chat['username']??$chat['title'],'timezone'=>date_default_timezone_get(),'server_time'=>date('c'),'schedule'=>['11:00','19:00']];}
 catch(Throwable $e){$result=['ok'=>false,'error'=>$e->getMessage()];}
 file_put_contents($root.'/telegram-setup-status.json',json_encode($result,JSON_UNESCAPED_UNICODE));exit(empty($result['ok'])?1:0);
}
$hour=(int)date('G');if(!in_array($hour,[11,19],true)||(int)date('i')>9)exit;
$slot=date('Y-m-d').'-'.$hour;$lock=fopen($private.'/publish.lock','c');if(!$lock||!flock($lock,LOCK_EX|LOCK_NB))exit;chmod($private.'/publish.lock',0600);
$stateFile=$private.'/history.json';$state=is_file($stateFile)?json_decode(file_get_contents($stateFile),true,512,JSON_THROW_ON_ERROR):['slots'=>[],'used'=>[]];
function saveHistory():void{global $state,$stateFile;$temp=$stateFile.'.tmp';file_put_contents($temp,json_encode($state,JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR));chmod($temp,0600);rename($temp,$stateFile);}
if(isset($state['slots'][$slot]))exit;
$pool=json_decode(file_get_contents(__DIR__.'/telegram-pool.json'),true,512,JSON_THROW_ON_ERROR);
$available=array_values(array_filter($pool,fn($post)=>!in_array($post['id'],$state['used'],true)));
if(!$available){error_log('AY Telegram: all eligible paragraphs already published');exit(1);}
$post=$available[random_int(0,count($available)-1)];
// Save before sending: an ambiguous network failure must never cause a duplicate post.
$state['slots'][$slot]=['status'=>'sending','post'=>$post['id'],'at'=>date('c')];saveHistory();
try{
 $message=htmlspecialchars($post['text'],ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8')."\n\n<b>".htmlspecialchars($post['label'],ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8').'</b>';
 $result=telegram('sendMessage',['chat_id'=>$config['channel'],'text'=>$message,'parse_mode'=>'HTML','link_preview_options'=>['is_disabled'=>true],'reply_markup'=>['inline_keyboard'=>[[['text'=>'Читать в библиотеке','url'=>$post['link']]]]]]);
 $state['slots'][$slot]['status']='sent';$state['slots'][$slot]['message_id']=$result['message_id'];$state['used'][]=$post['id'];saveHistory();
}catch(Throwable $e){$state['slots'][$slot]['status']='needs_review';$state['slots'][$slot]['error']=$e->getMessage();saveHistory();error_log('AY Telegram: delivery requires review for '.$slot);exit(1);}
