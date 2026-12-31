<?php
// Search all locally stored books, including the imported Grani edition.
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
require_once __DIR__.'/morphology.php';
require_once __DIR__.'/public-cache.php';
function respond(array $data): void {echo json_encode($data,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);exit;}
function failure(): void {http_response_code(502);respond(['error'=>'Не удалось выполнить поиск']);}
function norm(string $s): string {return str_replace('ё','е',mb_strtolower(preg_replace('/\s+/u',' ',$s),'UTF-8'));}
function excerpt(string $text,array $terms): string {
 $text=trim(preg_replace('/\s+/u',' ',$text));$positions=[];
 foreach($terms as $term){$p=mb_strpos(norm($text),$term,0,'UTF-8');if($p!==false)$positions[]=$p;}
 $start=max(0,($positions?min($positions):0)-80);
 if($start){$space=mb_strrpos(mb_substr($text,0,$start,'UTF-8'),' ',0,'UTF-8');$start=$space===false?0:$space+1;}
 return ($start?'…':'').mb_substr($text,$start,340,'UTF-8').(mb_strlen($text,'UTF-8')>$start+340?'…':'');
}
$q=$_GET['q']??'';if(!is_string($q)||!function_exists('mb_strtolower'))failure();$q=mb_substr(trim($q),0,150,'UTF-8');$page=max(1,(int)($_GET['page']??1));
if(mb_strlen($q,'UTF-8')<2)respond(['total'=>0,'page'=>1,'pages'=>0,'results'=>[]]);
preg_match_all('/[\p{L}\p{N}_]+/u',norm($q),$m);$terms=$m[0];if(!$terms)respond(['total'=>0,'page'=>1,'pages'=>0,'results'=>[]]);
$scope=$_GET['scope']??'all';if(!is_string($scope)||!in_array($scope,['all','teaching','grani','notebooks'],true))$scope='all';
$dir=public_cache_directory('search');$file=$dir?$dir.'/'.hash('sha256',(@filemtime(__DIR__.'/../routes-manifest.json')?:0).'|'.$scope.'|'.implode(' ',$terms)).'.json':null;
$matches=null;if($file&&!is_link($file)&&is_file($file)&&filemtime($file)>time()-3600)$matches=json_decode(file_get_contents($file),true);
if(!is_array($matches)){
 $matches=[];$catalog=json_decode(file_get_contents(__DIR__.'/../catalog.json'),true);
 $notebookRows=[];if(!is_file(__DIR__.'/../data/search/urusvati.jsonl')){$urusvati=json_decode(file_get_contents(__DIR__.'/../data/urusvati.json'),true);foreach($urusvati['cards'] as $i=>$r){$r['title']='Международная политика · '.$r['number'];$r['section']=true;$r['number']=null;$r['hash']='#worlds/157/'.$i;$notebookRows[]=$r;}foreach($urusvati['letters'] as $pid=>$r){$r['section']=true;$r['hash']='#notebook/'.$pid;$notebookRows[]=$r;}}
 $catalog[]=['id'=>'urusvati','title'=>'Тетради Урусвати. Миры земные и Тонкие'];
 foreach($catalog as $book){
  if($scope==='notebooks'&&($book['kind']??'')!=='archive-notebook'&&($book['group']??'')!=='archive'&&$book['id']!=='urusvati')continue;
  if($scope==='grani'&&strpos($book['title'],'Грани')!==0)continue;
  if($scope==='teaching'&&(in_array($book['group']??'',['additional','mahatma','archive'],true)||strpos($book['title'],'Грани')===0||$book['id']==='urusvati'))continue;
  $rows=$book['id']==='urusvati'&&!is_file(__DIR__.'/../data/search/urusvati.jsonl')?$notebookRows:stream_search_rows((string)$book['id']);
  foreach($rows as $i=>$row){
   $result=['book'=>$book['title'],'number'=>$row['coordinate']??$row['number']??$row['roman']??$row['title'],'date'=>$row['date']??'','letter'=>!empty($row['letter']),'section'=>!empty($row['section'])&&empty($row['number']),'hash'=>$row['hash']??'#read/'.$book['id'].'/'.$i];
   if(empty($row['text']))continue;$score=morphology_score($row['text'],$terms);if($score){$result['score']=$score;$result['snippet']=excerpt($row['text'],array_map('russian_stem',$terms));$matches[]=$result;}
  }
 }
 usort($matches,fn($a,$b)=>$b['score']<=>$a['score']);
 if($file)write_public_cache($dir,$file,json_encode($matches,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE));
}
$total=count($matches);$pages=(int)ceil($total/10);$page=min($page,max(1,$pages));respond(['total'=>$total,'page'=>$page,'pages'=>$pages,'results'=>array_slice($matches,($page-1)*10,10)]);
