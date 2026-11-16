<?php
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
function fail(int $status): void { http_response_code($status); echo json_encode(['error'=>'Не удалось загрузить текст'], JSON_UNESCAPED_UNICODE); exit; }
$path = $_GET['url'] ?? '';
if (!is_string($path) || strlen($path)>2000) fail(400);
$allowed=false;
foreach (glob(__DIR__.'/../data/*.json') as $file) {
 foreach (json_decode(file_get_contents($file), true) ?? [] as $row) {
  if (($row['url'] ?? '') === $path && !isset($row['text']) && strpos($path, '/%') === 0) { $allowed=true; break 2; }
 }
}
if (!$allowed) fail(404);
require_once __DIR__.'/public-cache.php';
$cacheDir=public_cache_directory('text');
$cache=$cacheDir?$cacheDir.'/'.hash('sha256',$path).'.json':null;
if ($cache&&!is_link($cache)&&is_file($cache)&&filemtime($cache)>time()-86400) { readfile($cache); exit; }
$origin='https://agniyoga.io'.$path;
if (function_exists('curl_init')) {
 $ch=curl_init($origin); curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_FOLLOWLOCATION=>false,CURLOPT_CONNECTTIMEOUT=>10,CURLOPT_TIMEOUT=>25,CURLOPT_USERAGENT=>'AgniYoga Reader']);
 $html=curl_exec($ch); $code=curl_getinfo($ch,CURLINFO_HTTP_CODE);curl_close($ch);if($code!==200||!is_string($html))fail(502);
} else {
 $context=stream_context_create(['http'=>['timeout'=>25,'follow_location'=>0,'header'=>"User-Agent: AgniYoga Reader\r\n"]]);
 $html=@file_get_contents($origin,false,$context);if($html===false)fail(502);
}
if(!preg_match('~<article[^>]*>(.*?)</article>~su',$html,$m))fail(502);
$text=preg_replace('~<(script|style|nav|header)[^>]*>.*?</\1>~su','',$m[1]);
$text=preg_replace('~<br\s*/?>|</p>|</h\d>|</div>~iu',"\n",$text);
$text=html_entity_decode(strip_tags($text),ENT_QUOTES|ENT_HTML5,'UTF-8');
$text=trim(preg_replace('/\n[\t ]*\n+/u',"\n\n",$text));
$json=json_encode(['text'=>$text],JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);
if($cache)write_public_cache($cacheDir,$cache,$json);echo $json;
