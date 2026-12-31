<?php
defined('ABSPATH') || exit;
require_once __DIR__.'/morphology.php';
function ayl_route_id($path){global $wpdb;return (int)$wpdb->get_var($wpdb->prepare("SELECT post_id FROM {$wpdb->prefix}ayl_routes WHERE path=%s",$path));}
add_action('parse_request',function($wp){
    $path='/'.trim(rawurldecode(parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH)),'/').'/';
    $base='/'.trim((string)wp_parse_url(home_url('/'),PHP_URL_PATH),'/');if($base!=='/'&&str_starts_with($path,$base.'/'))$path=substr($path,strlen($base));
    if($path==='/api/search.php/'){$wp->query_vars=['ayl_search'=>2];return;}
    if($path==='/search/'||isset($_GET['s'])){$wp->query_vars=['ayl_search'=>1];return;}
    $id=ayl_route_id($path);
    if(!$id&&preg_match('~^/notebooks/(\d+)/$~',$path,$m))$id=ayl_find('ayl_page','legacy:'.$m[1]);
    if(!$id&&preg_match('~^/worlds/international-politics/(?:page/(\d+)/)?$~',$path,$m)){$world_page=max(1,(int)($m[1]??1));$id=ayl_find('ayl_page','legacy:world-'.(($world_page-1)*5));}
if($id){$post=get_post($id);if($post&&$post->post_status==='publish')$wp->query_vars=['p'=>$id,'post_type'=>$post->post_type];if(isset($world_page))$wp->query_vars['ayl_world_page']=$world_page;}
},1);
add_filter('query_vars',function($vars){$vars[]='ayl_search';$vars[]='ayl_world_page';return $vars;});
add_filter('post_type_link',function($url,$post){
    if($post->post_type==='ayl_page'&&($path=get_post_meta($post->ID,'_ayl_path',true)))return home_url('/'.trim($path,'/').'/');
    if($post->post_type==='ayl_book'&&get_post_meta($post->ID,'_ayl_catalog',true))return home_url('/books/'.$post->post_name.'/');
    return $url;
},10,2);
add_action('template_redirect',function(){
    if((int)get_query_var('ayl_search')===2)wp_send_json(ayl_search(sanitize_text_field(wp_unslash($_GET['q']??'')),absint($_GET['page']??1),sanitize_key($_GET['scope']??'all')));
    if(get_query_var('ayl_search')){status_header(200);include get_theme_file_path('search.php');exit;}
},0);
add_action('rest_api_init',function(){
 register_rest_route('agni/v1','/legacy-route',['methods'=>'GET','permission_callback'=>'__return_true','callback'=>function($r){$hash=(string)$r->get_param('hash');$params=[];
        if(preg_match('~^(#(?:read/[^/]+/\d+|collection/\d+))(?:/(.+))?$~',$hash,$m)){$hash=$m[1];if(!empty($m[2]))parse_str(rawurldecode($m[2]),$params);}
        if(preg_match('~^#collection/(\d+)$~',$hash,$m))$id=ayl_find('ayl_collection',$m[1]);else $id=ayl_route_id($hash);
        $post=$id?get_post($id):null;$url=$post&&$post->post_status==='publish'?get_permalink($id):null;
        if($url){$allowed=array_intersect_key($params,array_flip(['from-collection','collection-post','collection-page','collection-excerpt','q','page','post']));if(isset($allowed['post'])){$allowed['collection-post']=$allowed['post'];unset($allowed['post']);}$url=add_query_arg($allowed,$url);}return ['url'=>$url];}]);
 register_rest_route('agni/v1','/search',['methods'=>'GET','permission_callback'=>'__return_true','callback'=>function($r){$result=$r->get_param('collection_id')?ayl_search_collection((int)$r->get_param('collection_id'),(string)$r->get_param('q'),max(1,(int)$r->get_param('page'))):ayl_search((string)$r->get_param('q'),max(1,(int)$r->get_param('page')),(string)$r->get_param('scope'),(int)$r->get_param('book_id'));foreach($result['results'] as &$row)$row['snippetHTML']=function_exists('cor_search_mark')?cor_search_mark($row['snippet'],(string)$r->get_param('q')):esc_html($row['snippet']);return $result;}]);
});
function ayl_search($query,$page=1,$scope='all',$book_id=0){
 global $wpdb;$query=mb_substr(trim($query),0,150);$page=max(1,$page);$empty=['total'=>0,'page'=>1,'pages'=>0,'results'=>[]];if(mb_strlen($query)<2)return $empty;
 $tokens=ayl_search_tokens($query);if(!$tokens)return $empty;
 $unions=[];
 foreach($tokens as $i=>$token){
  $roots=ayl_search_roots($token);
  $terms=array_values(array_unique(array_merge([$token],$roots)));
  $conditions=['term IN ('.implode(',',array_fill(0,count($terms),'%s')).')'];
  $args=array_merge([$i,$token,$roots[0]],$terms);
  $root=$roots[0];
  if(mb_strlen($root)>=3){$conditions[]='(term >= %s AND term < %s)';$args[]=$root;$args[]=$root.'􏿿';}

  $unions[]=$wpdb->prepare("SELECT post_id,%d AS qid,MAX(CASE WHEN term=%s THEN 30 WHEN term=%s THEN 15 ELSE 5 END) AS score FROM {$wpdb->prefix}ayl_terms WHERE ".implode(' OR ',$conditions)." GROUP BY post_id",...$args);
 }
 $filter="p.post_status='publish' AND (d.book_id=0 OR b.post_status='publish') AND NOT EXISTS(SELECT 1 FROM {$wpdb->postmeta} omitted WHERE omitted.post_id=p.ID AND omitted.meta_key='_ayl_omit_search')";
 $sections=['notebooks'=>['urusvati','legacy'],'teaching'=>['agni-yoga'],'grani'=>['grani'],'shelf'=>['shelf'],'mahatma'=>['mahatma'],'journal'=>['journal']];
 if(isset($sections[$scope]))$filter.=' AND d.section IN ('.implode(',',array_map(fn($s)=>$wpdb->prepare('%s',$s),$sections[$scope])).')';
 if($book_id)$filter.=$wpdb->prepare(' AND d.book_id=%d',$book_id);
 $match='SELECT post_id,SUM(score) AS score FROM ('.implode(' UNION ALL ',$unions).') hits GROUP BY post_id HAVING COUNT(*)='.count($tokens);
 $from=" FROM ($match) matched JOIN {$wpdb->prefix}ayl_documents d ON d.post_id=matched.post_id JOIN {$wpdb->posts} p ON p.ID=d.post_id LEFT JOIN {$wpdb->posts} b ON b.ID=d.book_id WHERE $filter";
 $total=(int)$wpdb->get_var('SELECT COUNT(*)'.$from);$pages=(int)ceil($total/10);$page=min($page,max(1,$pages));
 $rows=$wpdb->get_results('SELECT d.*,matched.score,b.post_title AS book_title'.$from.' ORDER BY matched.score DESC,d.post_id ASC LIMIT 10 OFFSET '.(($page-1)*10),ARRAY_A);$result=[];
 foreach($rows as $r){$snippet=ayl_search_snippet($r['body'],$tokens);$result[]=['id'=>(int)$r['post_id'],'book'=>$r['book_title']?:'Журнал','title'=>$r['title'],'url'=>get_permalink((int)$r['post_id']),'snippet'=>$snippet,'score'=>(int)$r['score']];}
 return ['total'=>$total,'page'=>$page,'pages'=>$pages,'results'=>$result];
}
function ayl_reindex_post($id){
 if(wp_is_post_revision($id)||wp_is_post_autosave($id))return;$post=get_post($id);if(!$post||!in_array($post->post_type,['ayl_page','post'],true))return;
 global $wpdb;$wpdb->delete($wpdb->prefix.'ayl_terms',['post_id'=>$id]);$wpdb->delete($wpdb->prefix.'ayl_documents',['post_id'=>$id]);
 if(get_post_meta($id,'_ayl_omit_search',true)||$post->post_status!=='publish'||($post->post_type==='ayl_page'&&!$post->post_parent))return;
 $body=trim(preg_replace('/\s+/u',' ',html_entity_decode(wp_strip_all_tags(preg_replace('/<[^>]+>/',' ',preg_replace('/<span class="[^"]*docx-note-ref[^"]*">.*?<\/span>/s','',$post->post_content))),ENT_QUOTES|ENT_HTML5,'UTF-8')));
 $section=$post->post_parent?(get_post_meta($post->post_parent,'_ayl_section',true)?:'urusvati'):'journal';
 $wpdb->insert($wpdb->prefix.'ayl_documents',['post_id'=>$id,'book_id'=>$post->post_parent,'section'=>$section,'title'=>$post->post_title,'body'=>$body]);
 preg_match_all('/[а-яёa-z0-9_]+/u',mb_strtolower($post->post_title.' '.$body),$m);$weights=[];foreach(array_unique($m[0]) as $token){$token=str_replace('ё','е',$token);$weights[$token]=30;$root=russian_stem($token);$weights[$root]=max($weights[$root]??0,15);}
 foreach(array_chunk($weights,300,true) as $chunk){$values=[];foreach($chunk as $term=>$weight)$values[]=$wpdb->prepare('(%s,%d,%d)',$term,$id,$weight);if($values)$wpdb->query("INSERT INTO {$wpdb->prefix}ayl_terms(term,post_id,weight) VALUES".implode(',',$values));}
}
add_action('save_post','ayl_reindex_post',100);
add_action('before_delete_post',function($id){global $wpdb;$wpdb->delete($wpdb->prefix.'ayl_terms',['post_id'=>$id]);$wpdb->delete($wpdb->prefix.'ayl_documents',['post_id'=>$id]);});

function ayl_excerpt_dom($html){
 $dom=new DOMDocument('1.0','UTF-8');$old=libxml_use_internal_errors(true);$dom->loadHTML('<?xml encoding="UTF-8"><html><body>'.$html.'</body></html>',LIBXML_HTML_NODEFDTD);libxml_clear_errors();libxml_use_internal_errors($old);return $dom;
}
function ayl_node_text($node){
 if($node instanceof DOMText)return $node->nodeValue;
 if($node instanceof DOMElement&&preg_match('/(?:^|\s)docx-note-ref(?:\s|$)/',$node->getAttribute('class')))return '';
 if($node instanceof DOMElement&&strtolower($node->tagName)==='br')return ' ';
 $text='';foreach($node->childNodes as $child)$text.=ayl_node_text($child);return $text;
}
function ayl_range_html($html,$segment){
 $dom=ayl_excerpt_dom($html);$p=$dom->getElementsByTagName('p')->item(0);if(!$p)return null;
 $text=ayl_node_text($p);if(hash('sha256',$text)!==($segment['digest']??''))return null;
 $start=(int)$segment['start'];$end=(int)$segment['end'];if($start<0||$end<=$start||$end>mb_strlen($text))return null;$offset=0;
 $trim=function($node)use(&$trim,&$offset,$start,$end){
  if($node instanceof DOMText){$length=mb_strlen($node->nodeValue);$a=max(0,$start-$offset);$b=min($length,$end-$offset);$offset+=$length;if($a>=$b){$node->parentNode->removeChild($node);return;}$node->nodeValue=mb_substr($node->nodeValue,$a,$b-$a);return;}
  if($node instanceof DOMElement&&preg_match('/(?:^|\s)docx-note-ref(?:\s|$)/',$node->getAttribute('class'))){if($offset<$start||$offset>$end)$node->parentNode->removeChild($node);return;}
  if($node instanceof DOMElement&&strtolower($node->tagName)==='br'){if($offset<$start||$offset>=$end)$node->parentNode->removeChild($node);$offset++;return;}
  foreach(iterator_to_array($node->childNodes) as $child)$trim($child);
 };
 $trim($p);return $dom->saveHTML($p);
}
function ayl_collection_items($id,$refs){
 $items=get_post_meta($id,'_ayl_items',true);if(is_array($items)&&$items)return $items;
 $items=[];foreach($refs as $i=>$ref)$items[]=['id'=>$ref['legacy_post']?:strval($i+1),'refs'=>[$i],'sources'=>[]];return $items;
}
function ayl_recovered_collection_refs($id,$item){
 // Only fill an empty imported card. Editor-managed references always win.
 if(!empty($item['refs'])||!preg_match('/^\d+$/D',(string)($item['id']??'')))return [];
 static $overlay=null;
 if($overlay===null){
  $file=__DIR__.'/verified-collection-recoveries.json';
  $overlay=is_readable($file)?json_decode(file_get_contents($file),true):[];
 }
 $topic=(string)get_post_meta($id,'_ayl_key',true);$post=(string)$item['id'];
 $result=[];
 foreach($overlay[$topic][$post]??[] as $entry){
  $path=$entry['path']??'';$segments=$entry['segments']??[];
  if(!preg_match('~^books/[\p{L}\p{N}-]+/[\p{L}\p{N}-]+/$~uD',$path)||!is_array($segments)||!$segments)return [];
  $page_id=ayl_route_id('/'.$path);$page=$page_id?get_post($page_id):null;
  if(!$page||$page->post_type!=='ayl_page'||$page->post_status!=='publish'||!$page->post_parent||get_post_status($page->post_parent)!=='publish')return [];
  $ref=['page_id'=>$page_id,'block_id'=>$segments[0]['block_id'],'segments'=>$segments,'source_path'=>$path,'legacy_post'=>$post,
        'date'=>$entry['date']??'','parallel_reading'=>!empty($entry['parallel_reading']),'reading_variant'=>!empty($entry['reading_variant'])];
  // Recheck the exact paragraph fingerprints, fail closed after source edits.
  if(ayl_resolve_ref($ref)===null)return [];
  $result[]=$ref;
 }
 return $result;
}
function ayl_collection_item_refs($id,$refs,$item){
 if(empty($item['refs']))return ayl_recovered_collection_refs($id,$item);
 $result=[];foreach($item['refs'] as $i)$result[$i]=$refs[$i]??null;
 return $result;
}
function ayl_source_citation($ref){
 $id=(int)($ref['source_page_id']??$ref['page_id']);$page=$id?get_post($id):null;if(!$page||!$page->post_parent)return '';
 $book=get_post($page->post_parent);$label=get_post_meta($id,'_ayl_label',true);$row=get_post_meta($id,'_ayl_row',true)?:[];$date=$row['date']??($ref['date']??'');
 $text='Из '.preg_replace('/^Тетрадь/u','Тетради',$book->post_title).', '.$label.' стр.'.($date?', '.$date:'');
 $anchor=$ref['segments'][0]['block_id']??$ref['block_id'];
 if(!empty($ref['whole_excerpt'])){
  static $targets=null;
  if($targets===null){
   $file=__DIR__.'/collection-anchors.json';
   $targets=is_readable($file)?json_decode(file_get_contents($file),true):[];
  }
  $target=$targets[$ref['page_id']]??null;
  $anchor=$target && $target[0]===$id && str_contains($page->post_content,'id="'.$target[1].'"') ? $target[1] : '';
 }
 return '<a class="source-link" href="'.esc_url(add_query_arg(['from-collection'=>get_post_meta(get_queried_object_id(),'_ayl_key',true),'collection-post'=>$ref['legacy_post']??''],get_permalink($id)).'#'.$anchor).'">'.esc_html($text).'</a>';
}
add_action('save_post_ayl_collection',function($id){
 if(empty($_POST['ayl_refs_nonce'])||!current_user_can('edit_post',$id))return;
 $refs=get_post_meta($id,'_ayl_refs',true)?:[];$old=get_post_meta($id,'_ayl_items',true);if(!$old)return;
 $by=[];$order=[];foreach($refs as $i=>$ref){$key=$ref['legacy_post']?:'new-'.$i;if(!isset($by[$key])){$by[$key]=['id'=>$key,'refs'=>[],'sources'=>[]];$order[]=$key;}$by[$key]['refs'][]=$i;}
 foreach($old as $item){if(isset($by[$item['id']]))$by[$item['id']]=array_merge($item,['refs'=>$by[$item['id']]['refs']]);elseif(empty($item['refs'])){$by[$item['id']]=$item;$order[]=$item['id'];}}
 update_post_meta($id,'_ayl_items',wp_slash(array_map(fn($key)=>$by[$key],$order)));
},30);
add_action('rest_api_init',function(){register_rest_route('agni/v1','/source-pages/(?P<id>\d+)',['methods'=>'GET','permission_callback'=>fn($r)=>current_user_can('edit_post',(int)$r['id']),'callback'=>function($r){$pages=get_posts(['post_type'=>'ayl_page','post_parent'=>(int)$r['id'],'numberposts'=>-1,'post_status'=>['publish','draft'],'orderby'=>'menu_order','order'=>'ASC']);return array_map(fn($p)=>['id'=>$p->ID,'title'=>$p->post_title],$pages);}]);});
// Forum transcriptions supplement empty imported items only. Keep them separate from verified book ranges.
function ayl_forum_excerpt($id,$item){
 if(!empty($item['refs'])||empty($item['id']))return null;
 static $index=null;
 if($index===null){
  $file=__DIR__.'/forum-excerpts.json';
  $index=is_readable($file)?(json_decode(file_get_contents($file),true)?:[]):[];
 }
 return $index[get_post_meta($id,'_ayl_key',true)][$item['id']]??null;
}
function ayl_search_collection($id,$query,$page=1){
 $post=get_post($id);if(!$post||$post->post_type!=='ayl_collection'||$post->post_status!=='publish')return ['total'=>0,'page'=>1,'pages'=>0,'results'=>[]];
 $query=mb_substr(trim($query),0,150);$tokens=ayl_search_tokens($query);if(mb_strlen($query)<2||!$tokens)return ['total'=>0,'page'=>1,'pages'=>0,'results'=>[]];
 $refs=get_post_meta($id,'_ayl_refs',true)?:[];$items=ayl_collection_items($id,$refs);$hits=[];
 foreach($items as $i=>$item){$ranges=ayl_collection_item_refs($id,$refs,$item);$text=$ranges?'':(ayl_forum_excerpt($id,$item)['text']??'');foreach($ranges as $ref)if($ref)$text.=' '.wp_strip_all_tags(preg_replace('~</(?:p|div|li|h[1-6])\s*>|<br\b[^>]*>~i',' ',ayl_resolve_ref($ref)?:''));$text=html_entity_decode($text,ENT_QUOTES|ENT_HTML5,'UTF-8');$score=morphology_score($text,$tokens);if($score)$hits[]=['id'=>$id,'book'=>$post->post_title,'title'=>'Материал '.$item['id'],'url'=>add_query_arg('item',$i+1,get_permalink($id)),'snippet'=>ayl_search_snippet($text,$tokens),'score'=>$score];}
 usort($hits,fn($a,$b)=>$b['score']<=>$a['score']);$total=count($hits);$pages=(int)ceil($total/10);$page=min(max(1,$page),max(1,$pages));return ['total'=>$total,'page'=>$page,'pages'=>$pages,'results'=>array_slice($hits,($page-1)*10,10)];
}
function ayl_source_ranges($page_id){
 $topic=sanitize_text_field(wp_unslash($_GET['from-collection']??''));$post=sanitize_text_field(wp_unslash($_GET['collection-post']??''));if(!$topic||!$post)return [];$id=ayl_find('ayl_collection',$topic);$collection=get_post($id);if(!$collection||$collection->post_status!=='publish')return [];
 $refs=get_post_meta($id,'_ayl_refs',true)?:[];$item_refs=$refs;
 foreach(ayl_collection_items($id,$refs) as $item)if(($item['id']??null)===$post){$item_refs=ayl_collection_item_refs($id,$refs,$item);break;}
 $result=[];foreach($item_refs as $ref)if($ref&&(($ref['page_id']??0)===$page_id&&($ref['legacy_post']??'')===$post&&ayl_resolve_ref($ref)!==null)){foreach($ref['segments']??[['block_id'=>$ref['block_id'],'whole'=>true]] as $segment)$result[]=$segment;}return $result;
}

add_filter('redirect_canonical',fn($redirect)=>get_query_var('ayl_world_page')?false:$redirect);
add_action('updated_post_meta',function($meta_id,$object_id,$key,$value){
    if($key!=='_ayl_section'||get_post_type($object_id)!=='ayl_book')return;
    global $wpdb;$wpdb->update($wpdb->prefix.'ayl_documents',['section'=>sanitize_key($value)],['book_id'=>$object_id]);
},10,4);
