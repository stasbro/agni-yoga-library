<?php
declare(strict_types=1);
function russian_stem(string $input): string {
 static $cache=[];$word=str_replace('ё','е',mb_strtolower($input,'UTF-8'));if(isset($cache[$word]))return $cache[$word];if(!preg_match('/[аеиоуыэюя]/u',$word,$m,PREG_OFFSET_CAPTURE))return $word;$end=$m[0][1]+strlen($m[0][0]);$head=substr($word,0,$end);$rv=substr($word,$end);$v=preg_replace('/(?:ившись|ывшись|ивши|ывши|ив|ыв)$/u','',$rv);if($v===$rv)$v=preg_replace('/(?<=[ая])(?:вшись|вши|в)$/u','',$rv);if($v!==$rv)$rv=$v;else{$rv=preg_replace('/(?:ся|сь)$/u','',$rv);$v=preg_replace('/(?:ими|ыми|его|ого|ему|ому|ее|ие|ые|ое|ей|ий|ый|ой|ем|им|ым|ом|их|ых|ую|юю|ая|яя|ою|ею)$/u','',$rv);if($v!==$rv)$rv=preg_replace('/(?<=[ая])(?:ем|нн|вш|ющ|щ)$/u','',preg_replace('/(?:ивш|ывш|ующ)$/u','',$v));else{$v=preg_replace('/(?:ила|ыла|ена|ейте|уйте|ите|или|ыли|ей|уй|ил|ыл|им|ым|ен|ило|ыло|ено|ят|ует|уют|ит|ыт|ены|ить|ыть|ишь|ую|ю)$/u','',$rv);if($v===$rv)$v=preg_replace('/(?<=[ая])(?:ла|на|ете|йте|ли|й|л|ем|н|ло|но|ет|ны|ть|ешь|нно)$/u','',$rv);$rv=$v!==$rv?$v:preg_replace('/(?:иями|иях|ями|ами|ией|иям|ием|ев|ов|еи|ии|ой|ия|ья|ию|ью|ие|ье|ей|ий|ям|ем|ам|ом|ах|ях|а|я|ы|и|ь|й|о|у|е|ю)$/u','',$rv);}}$result=$head.preg_replace('/и$/u','',$rv);if(preg_match('/[аеиоуыэюя][^аеиоуыэюя].*?[аеиоуыэюя][^аеиоуыэюя]/u',$result,$r)&&preg_match('/ость?$/u',$result,$tail,PREG_OFFSET_CAPTURE)&&$tail[0][1]>=strlen($r[0]))$result=preg_replace('/ость?$/u','',$result);$result=preg_replace('/ь$/u','',preg_replace('/нн$/u','н',preg_replace('/ейше?$/u','',$result)));if(count($cache)<100000)$cache[$word]=$result;return $result;
}
// Keep the same matching rules for the index, collection search and displayed snippets.
function ayl_search_normalize(string $word): string {
 return str_replace('ё','е',mb_strtolower($word,'UTF-8'));
}
function ayl_search_tokens(string $query): array {
 preg_match_all('/[а-яёa-z0-9_]+/u',ayl_search_normalize(mb_substr(trim($query),0,150)), $m);
 return array_slice(array_values(array_unique($m[0])),0,8);
}
// MorphyNet-derived shards use the same stems already stored in ayl_terms.
// Load only necessary first-letter shards, once per request.
function ayl_search_lexeme(string $stem): array {
 static $shards=[];
 if(!preg_match('/^[а-я]/u',$stem))return [];
 $code=mb_ord(mb_substr($stem,0,1),'UTF-8');
 if(!array_key_exists($code,$shards)){
  $path=__DIR__.'/search-lexicon/'.$code.'.json';
  $shards[$code]=is_readable($path)?(json_decode(file_get_contents($path),true)?:[]):[];
 }
 return $shards[$code][$stem]??[];
}
function ayl_search_roots(string $term): array {
 static $cache=[];
 $root=russian_stem($term);
 if(isset($cache[$root]))return $cache[$root];
 if(!preg_match('/^[а-я]{2,}$/u',$root))return [$root];
 $data=ayl_search_lexeme($root);
 // Start from the query stem and its dictionary lemma(s). Keep the derivation
 // neighborhood bounded rather than joining entire potentially ambiguous families.
 $bases=array_values(array_unique(array_merge([$root],array_slice($data['b']??[],0,8))));
 $roots=$bases;$direct=[];
 foreach($bases as $base){
  $entry=ayl_search_lexeme($base);
  $roots=array_merge($roots,$entry['f']??[]);
  $direct=array_merge($direct,$entry['d']??[]);
 }
 $direct=array_values(array_unique($direct));
 $roots=array_merge($roots,$direct);
 foreach($direct as $neighbor){
  $entry=ayl_search_lexeme($neighbor);
  $roots=array_merge($roots,$entry['f']??[]);
 }
 // Siblings via a shared base (e.g. учение — учить — учитель).
 // Do not walk through large ambiguous hubs or recursively expand remote words.
 $siblings=[];
 foreach($direct as $neighbor){
  $links=ayl_search_lexeme($neighbor)['d']??[];
  if(count($links)<=40)$siblings=array_merge($siblings,$links);
 }
 $roots=array_merge($roots,array_values(array_unique($siblings)));
 foreach(array_slice(array_values(array_unique($siblings)),0,64) as $sibling){
  $roots=array_merge($roots,ayl_search_lexeme($sibling)['f']??[]);
 }
 // Maintain the two known loanword links even if the optional data is missing.
 foreach([['космос','космическ'],['космолог','космологическ']] as $family){
  if(in_array($root,$family,true))$roots=array_merge([$root],$family,$roots);
 }
 return $cache[$root]=array_slice(array_values(array_unique($roots)),0,96);
}
function ayl_search_word_score(string $word,string $term,array $roots): int {
 $word=ayl_search_normalize($word);$term=ayl_search_normalize($term);
 if($word===$term)return 30;
 $stem=russian_stem($word);
 $primary=$roots[0]??russian_stem($term);
 if($stem===$primary||$word===$primary)return 15;
 if(in_array($stem,$roots,true)||in_array($word,$roots,true))return 5;
 // Retain existing same-stem-prefix search for unknown/partial words.
 // Prefix expansion applies only to the original stem, not every derivative.
 if(mb_strlen($primary,'UTF-8')>=3&&(str_starts_with($word,$primary)||str_starts_with($stem,$primary)))return 5;
 return 0;
}
function morphology_score(string $text,array $terms): int {
 preg_match_all('/[а-яёa-z0-9_]+/u',ayl_search_normalize($text),$m);
 $words=array_unique($m[0]);$score=0;
 foreach($terms as $term){
  $roots=ayl_search_roots($term);$best=0;
  foreach($words as $word){$best=max($best,ayl_search_word_score($word,$term,$roots));if($best===30)break;}
  if(!$best)return 0;$score+=$best;
 }
 return $score+(mb_strpos(preg_replace('/\s+/u',' ',ayl_search_normalize($text)),implode(' ',$terms))!==false?100:0);
}
function ayl_search_snippet(string $text,array $terms,int $limit=340): string {
 $text=trim(preg_replace('/\s+/u',' ',$text));
 $length=mb_strlen($text);
 if($length<=$limit)return $text;
 $groups=array_map('ayl_search_roots',$terms);
 preg_match_all('/[а-яёa-z0-9_]+/iu',$text,$words,PREG_OFFSET_CAPTURE);
 $position=null;
 foreach($words[0] as [$word,$offset]){
  foreach($terms as $i=>$term){
   if(ayl_search_word_score($word,$term,$groups[$i])){
    $position=mb_strlen(substr($text,0,$offset));break 2;
   }
  }
 }
 $start=max(0,($position??0)-100);
 // Start and end at word boundaries, not mid-word.
 if($start>0){
  $space=mb_strpos($text,' ',$start);
  if($space!==false&&($position===null||$space<$position))$start=$space+1;
 }
 $end=min($length,$start+$limit);
 if($end<$length){
  $window=mb_substr($text,$start,$limit);
  $space=mb_strrpos($window,' ');
  if($space!==false&&($position===null||$start+$space>$position))$end=$start+$space;
 }
 return ($start?'…':'').mb_substr($text,$start,$end-$start).($end<$length?'…':'');
}
function stream_search_rows(string $id): Generator {$file=__DIR__.'/../data/search/'.$id.'.jsonl';if(is_file($file)){$handle=fopen($file,'r');try{while(($line=fgets($handle))!==false){$row=json_decode($line,true);if(is_array($row))yield $row;}}finally{fclose($handle);}}else{foreach(json_decode(file_get_contents(__DIR__.'/../data/'.(int)$id.'.json'),true) as $row)yield $row;}}
